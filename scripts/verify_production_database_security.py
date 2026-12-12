"""Verify the production MCP PostgreSQL role without exposing its connection URL."""

from __future__ import annotations

import getpass
import json
import os
import sys
from pathlib import Path
from runpy import run_path
from urllib.parse import unquote, urlsplit

import psycopg
from psycopg import errors
from psycopg.conninfo import conninfo_to_dict
from sqlalchemy import URL

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = run_path(str(ROOT / "scripts/bootstrap_production_mcp_role.py"))
build_admin_external_parameters = BOOTSTRAP["build_admin_external_parameters"]

SCOPED_TABLES = (
    "suppliers",
    "purchase_orders",
    "purchase_order_items",
    "invoices",
    "invoice_items",
    "goods_receipts",
    "receipt_items",
    "payments",
    "investigation_cases",
)
EXPECTED_ROLE = "resolveops_mcp_runtime"
SELECT_TABLES = (*SCOPED_TABLES, "policy_documents")
NON_MCP_TABLES = (
    "demo_sessions",
    "agent_runs",
    "tool_executions",
    "run_events",
    "findings",
    "action_proposals",
    "approvals",
    "audit_events",
)


class ConnectionUrlError(ValueError):
    """A sanitized connection URL validation failure."""

    def __init__(self, category: str) -> None:
        super().__init__(category)
        self.category = category


class VerificationStageError(RuntimeError):
    """A database error tagged with a non-sensitive verifier stage."""

    def __init__(self, stage: str, cause: psycopg.Error) -> None:
        super().__init__(stage)
        self.stage = stage
        self.cause = cause


def execute_stage(
    cursor: psycopg.Cursor[object],
    stage: str,
    query: str,
    params: object | None = None,
) -> None:
    try:
        cursor.execute(query, params)
    except psycopg.Error as exc:
        raise VerificationStageError(stage, exc) from None


def inspect_connection_input(dsn: str) -> dict[str, object]:
    try:
        parsed = urlsplit(dsn)
        username = unquote(parsed.username or "")
        hostname = parsed.hostname or ""
        # Accessing ``port`` validates an explicitly supplied value. PostgreSQL's
        # default port is valid when the URL omits it.
        _ = parsed.port
    except ValueError as exc:
        raise ConnectionUrlError("invalid_connection_url") from exc

    if (
        parsed.scheme not in {"postgres", "postgresql"}
        or username != EXPECTED_ROLE
        or not hostname
        or parsed.password is None
        or not parsed.path.lstrip("/")
    ):
        raise ConnectionUrlError("invalid_connection_url")
    if "." not in hostname:
        raise ConnectionUrlError("private_internal_url_not_reachable_locally")
    try:
        connection_parameters = conninfo_to_dict(dsn)
        effective_username = connection_parameters.get("user", "")
    except psycopg.Error as exc:
        raise ConnectionUrlError("invalid_connection_url") from exc
    explicit_options = connection_parameters.get("options", "")
    process_options = os.environ.get("PGOPTIONS", "")
    return {
        "connection_source": "hidden_prompt",
        "parsed_input_username": username,
        "effective_connection_username": effective_username,
        "input_identity_match": username == effective_username == EXPECTED_ROLE,
        "explicit_connection_options_present": bool(explicit_options),
        "explicit_options_request_role": "role=" in explicit_options.lower(),
        "process_pgoptions_present": bool(process_options),
        "process_pgoptions_requests_role": "role=" in process_options.lower(),
        "service_parameter_present": bool(connection_parameters.get("service")),
    }


def diagnose_role_transition(dsn: str) -> dict[str, object]:
    input_identity = inspect_connection_input(dsn)
    if not input_identity["input_identity_match"]:
        return {
            "status": "FAIL",
            "category": "effective_connection_username_mismatch",
            **input_identity,
        }

    try:
        connection = psycopg.connect(dsn, connect_timeout=15)
    except psycopg.Error as exc:
        raise VerificationStageError("connection", exc) from None
    connection.read_only = True

    with connection, connection.cursor() as cursor:
        execute_stage(
            cursor,
            "identity_and_runtime_settings",
            """
            SELECT session_user, current_user,
                   current_setting('session_authorization', true),
                   current_setting('role', true),
                   current_setting('is_superuser', true),
                   current_setting('row_security', true),
                   current_setting('transaction_read_only', true),
                   current_setting('default_transaction_read_only', true)
            """,
        )
        (
            session_username,
            current_username,
            session_authorization,
            active_role_setting,
            active_role_is_superuser,
            row_security,
            transaction_read_only,
            default_transaction_read_only,
        ) = cursor.fetchone()

        execute_stage(
            cursor,
            "role_flags",
            """
            SELECT rolname, rolsuper, rolcreatedb, rolcreaterole, rolreplication,
                   rolbypassrls, rolinherit, rolcanlogin
            FROM pg_roles
            WHERE rolname IN (session_user, current_user)
            ORDER BY rolname
            """,
        )
        role_rows = cursor.fetchall()
        role_flags = {
            name: {
                "superuser": superuser,
                "create_database": create_database,
                "create_role": create_role,
                "replication": replication,
                "bypass_rls": bypass_rls,
                "inherit": inherit,
                "can_login": can_login,
            }
            for (
                name,
                superuser,
                create_database,
                create_role,
                replication,
                bypass_rls,
                inherit,
                can_login,
            ) in role_rows
        }

        execute_stage(
            cursor,
            "role_membership",
            """
            SELECT
              pg_has_role(session_user, current_user, 'MEMBER'),
              pg_has_role(session_user, current_user, 'USAGE'),
              pg_has_role(session_user, current_user, 'SET'),
              COALESCE(m.admin_option, false),
              COALESCE(m.inherit_option, false),
              COALESCE(m.set_option, false)
            FROM pg_roles AS member_role
            JOIN pg_roles AS granted_role ON granted_role.rolname = current_user
            LEFT JOIN pg_auth_members AS m
              ON m.member = member_role.oid AND m.roleid = granted_role.oid
            WHERE member_role.rolname = session_user
            """,
        )
        (
            member_of_active_role,
            inherits_active_role,
            can_set_active_role,
            direct_admin_option,
            direct_inherit_option,
            direct_set_option,
        ) = cursor.fetchone()

        execute_stage(
            cursor,
            "startup_role_settings",
            """
            WITH ids AS (
              SELECT
                (SELECT oid FROM pg_roles WHERE rolname = session_user) AS session_oid,
                (SELECT oid FROM pg_database WHERE datname = current_database()) AS database_oid
            ), settings AS (
              SELECT s.setrole, s.setdatabase,
                     lower(split_part(item, '=', 1)) AS setting_name,
                     split_part(item, '=', 2) AS setting_value
              FROM pg_db_role_setting AS s
              CROSS JOIN LATERAL unnest(s.setconfig) AS item
            )
            SELECT
              COALESCE(bool_or(
                setrole = session_oid AND setdatabase = 0
                AND setting_name = 'role' AND setting_value = current_user
              ), false),
              COALESCE(bool_or(
                setrole = session_oid AND setdatabase = database_oid
                AND setting_name = 'role' AND setting_value = current_user
              ), false),
              COALESCE(bool_or(
                setrole = 0 AND setdatabase = database_oid
                AND setting_name = 'role' AND setting_value = current_user
              ), false),
              COALESCE(bool_or(setting_name = 'session_authorization'), false)
            FROM settings CROSS JOIN ids
            """,
        )
        (
            role_global_setting_selects_active,
            role_database_setting_selects_active,
            database_setting_selects_active,
            session_authorization_setting_present,
        ) = cursor.fetchone()

        connection.rollback()

    return {
        "status": "BLOCKED",
        "category": "elevated_current_role",
        **input_identity,
        "session_user": session_username,
        "current_user": current_username,
        "session_authorization": session_authorization,
        "active_role_setting": active_role_setting,
        "active_role_is_superuser": active_role_is_superuser == "on",
        "row_security_enabled": row_security == "on",
        "diagnostic_transaction_read_only": transaction_read_only == "on",
        "role_default_transaction_read_only": default_transaction_read_only == "on",
        "session_role_flags": role_flags.get(session_username, {}),
        "active_role_flags": role_flags.get(current_username, {}),
        "member_of_active_role": bool(member_of_active_role),
        "inherits_active_role": bool(inherits_active_role),
        "can_set_active_role": bool(can_set_active_role),
        "direct_membership_admin_option": bool(direct_admin_option),
        "direct_membership_inherit_option": bool(direct_inherit_option),
        "direct_membership_set_option": bool(direct_set_option),
        "role_global_setting_selects_active": bool(role_global_setting_selects_active),
        "role_database_setting_selects_active": bool(role_database_setting_selects_active),
        "database_setting_selects_active": bool(database_setting_selects_active),
        "session_authorization_setting_present": bool(session_authorization_setting_present),
    }


def classify_database_error(exc: psycopg.Error, *, stage: str = "connection") -> dict[str, object]:
    message = str(exc).lower()
    sqlstate = exc.sqlstate
    if sqlstate in {"28P01", "28000"} or any(
        marker in message
        for marker in (
            "password authentication failed",
            "authentication failed",
            "no password supplied",
        )
    ):
        category = "authentication_failure"
    elif any(
        marker in message for marker in ("ssl", "tls", "certificate verify failed", "certificate")
    ):
        category = "ssl_failure"
    elif any(
        marker in message
        for marker in ("timeout expired", "connection timed out", "connect timeout")
    ):
        category = "connection_timeout"
    elif any(
        marker in message
        for marker in (
            "could not translate host name",
            "name or service not known",
            "nodename nor servname provided",
            "getaddrinfo failed",
        )
    ):
        category = "dns_resolution_failure"
    elif "connection refused" in message:
        category = "connection_refused"
    elif "network is unreachable" in message or "no route to host" in message:
        category = "network_unreachable"
    elif any(
        marker in message for marker in ("invalid connection option", "invalid dsn", "missing =")
    ):
        category = "invalid_connection_url"
    elif sqlstate in {"08001", "08003", "08004", "08006", "08007", "08P01"}:
        category = "connection_failure"
    else:
        category = "database_verification_error"
    return {
        "status": "ERROR",
        "category": category,
        "stage": stage,
        "sqlstate": sqlstate or "unavailable",
    }


def load_known_session_id(admin_parameters: dict[str, object]) -> str:
    try:
        connection = psycopg.connect(**admin_parameters, connect_timeout=15)
    except psycopg.Error as exc:
        raise VerificationStageError("administrator_connection", exc) from None
    with connection:
        connection.read_only = True
        with connection.cursor() as cursor:
            execute_stage(
                cursor,
                "administrator_identity",
                "SELECT session_user, current_user",
            )
            if cursor.fetchone() != ("resolveops_admin", "resolveops_admin"):
                raise RuntimeError("Administrator identity validation failed")
            execute_stage(
                cursor,
                "known_session_lookup",
                "SELECT id::text FROM demo_sessions ORDER BY created_at DESC LIMIT 1",
            )
            row = cursor.fetchone()
            connection.rollback()
    if row is None:
        raise RuntimeError("No production session is available for RLS verification")
    return str(row[0])


def verify(dsn: str, known_session_id: str | None = None) -> dict[str, object]:
    input_identity = inspect_connection_input(dsn)
    if not input_identity["input_identity_match"]:
        return {
            "status": "FAIL",
            "category": "effective_connection_username_mismatch",
            **input_identity,
            "session_user": "not_connected",
            "current_user": "not_connected",
        }

    try:
        connection = psycopg.connect(dsn, connect_timeout=15)
    except psycopg.Error as exc:
        raise VerificationStageError("connection", exc) from None

    with connection, connection.cursor() as cursor:
        execute_stage(
            cursor,
            "authenticated_identity",
            """
            SELECT session_user, current_user,
                   current_setting('transaction_read_only', true) = 'on'
            """,
        )
        session_username, current_username, transaction_read_only = cursor.fetchone()
        if (
            session_username != EXPECTED_ROLE
            or current_username != EXPECTED_ROLE
            or not transaction_read_only
        ):
            return {
                "status": "FAIL",
                "category": "authenticated_identity_mismatch",
                **input_identity,
                "session_user": session_username,
                "current_user": current_username,
                "transaction_read_only": bool(transaction_read_only),
            }

        execute_stage(
            cursor,
            "role_flags",
            """
            SELECT rolname, rolsuper, rolcreatedb, rolcreaterole,
                   rolreplication, rolbypassrls, rolinherit
                FROM pg_roles WHERE rolname = current_user
                """,
        )
        role = cursor.fetchone()
        if role is None:
            raise RuntimeError("Connected role was not found")

        execute_stage(
            cursor,
            "schema_create_privilege",
            "SELECT has_schema_privilege(current_user, 'public', 'CREATE')",
        )
        can_create_in_public = bool(cursor.fetchone()[0])

        execute_stage(
            cursor,
            "database_creation_privileges",
            """
            SELECT
              has_database_privilege(current_user, current_database(), 'CREATE'),
              has_database_privilege(current_user, current_database(), 'TEMPORARY')
            """,
        )
        can_create_schema, can_create_temp = cursor.fetchone()

        execute_stage(
            cursor,
            "dangerous_role_membership",
            """
            SELECT EXISTS (
              SELECT 1 FROM pg_roles AS candidate
              WHERE candidate.rolname <> current_user
                AND (
                  candidate.rolsuper OR candidate.rolcreatedb OR candidate.rolcreaterole
                  OR candidate.rolreplication OR candidate.rolbypassrls
                  OR candidate.oid IN (
                    SELECT DISTINCT c.relowner FROM pg_class AS c
                    JOIN pg_namespace AS n ON n.oid = c.relnamespace
                    WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p')
                  )
                )
                AND (
                  pg_has_role(current_user, candidate.rolname, 'USAGE')
                  OR pg_has_role(current_user, candidate.rolname, 'SET')
                )
            )
            """,
        )
        dangerous_membership = bool(cursor.fetchone()[0])

        select_grants: dict[str, bool] = {}
        write_grants: dict[str, bool] = {}
        for table in SELECT_TABLES:
            execute_stage(
                cursor,
                "approved_table_privileges",
                """
                    SELECT
                      has_table_privilege(current_user, %s, 'SELECT'),
                      has_table_privilege(
                        current_user, %s,
                        'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'
                      )
                    """,
                (f"public.{table}", f"public.{table}"),
            )
            can_select, can_write = cursor.fetchone()
            select_grants[table] = bool(can_select)
            write_grants[table] = bool(can_write)

        forbidden_select: dict[str, bool] = {}
        for table in NON_MCP_TABLES:
            execute_stage(
                cursor,
                "non_mcp_table_privileges",
                "SELECT has_table_privilege(current_user, %s, 'SELECT')",
                (f"public.{table}",),
            )
            forbidden_select[table] = bool(cursor.fetchone()[0])

        execute_stage(
            cursor,
            "rls_table_metadata",
            """
                SELECT c.relname, c.relrowsecurity,
                       pg_get_userbyid(c.relowner) = current_user AS role_owns_table
                FROM pg_class AS c
                JOIN pg_namespace AS n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public' AND c.relname = ANY(%s)
                ORDER BY c.relname
                """,
            (list(SCOPED_TABLES),),
        )
        rls_rows = cursor.fetchall()

        execute_stage(
            cursor,
            "rls_policy_metadata",
            """
                SELECT tablename, cmd, CAST(%s AS name) = ANY(roles), qual
                FROM pg_policies
                WHERE schemaname = 'public' AND tablename = ANY(%s)
                ORDER BY tablename
                """,
            (EXPECTED_ROLE, list(SCOPED_TABLES)),
        )
        policies = cursor.fetchall()
        policy_tables = {
            table
            for table, command, applies_to_runtime, expression in policies
            if command == "SELECT"
            and applies_to_runtime
            and "app.demo_session_id" in (expression or "")
            and "session_id" in (expression or "")
        }

        execute_stage(
            cursor,
            "empty_session_scope_setup",
            "SELECT set_config('app.demo_session_id', '', true)",
        )
        empty_scope_results: dict[str, bool] = {}
        for table in SCOPED_TABLES:
            execute_stage(
                cursor,
                "empty_session_scope_read",
                f'SELECT count(*) = 0 FROM public."{table}"',
            )
            empty_scope_results[table] = bool(cursor.fetchone()[0])

        known_scope_results: dict[str, bool] = {}
        known_scope_has_cases = False
        if known_session_id is not None:
            execute_stage(
                cursor,
                "known_session_scope_setup",
                "SELECT set_config('app.demo_session_id', %s, true)",
                (known_session_id,),
            )
            for table in SCOPED_TABLES:
                execute_stage(
                    cursor,
                    "known_session_scope_read",
                    (
                        f"SELECT COALESCE(bool_and(session_id = %s::uuid), true) "
                        f'FROM public."{table}"'
                    ),
                    (known_session_id,),
                )
                known_scope_results[table] = bool(cursor.fetchone()[0])
            execute_stage(
                cursor,
                "known_session_scope_visibility",
                "SELECT count(*) > 0 FROM public.investigation_cases",
            )
            known_scope_has_cases = bool(cursor.fetchone()[0])

        denied_write = False
        execute_stage(cursor, "denied_write_savepoint", "SAVEPOINT verify_denied_write")
        try:
            cursor.execute("UPDATE public.investigation_cases SET status = status WHERE false")
        except (errors.InsufficientPrivilege, errors.ReadOnlySqlTransaction):
            denied_write = True
            cursor.execute("ROLLBACK TO SAVEPOINT verify_denied_write")
        finally:
            execute_stage(
                cursor,
                "denied_write_savepoint_release",
                "RELEASE SAVEPOINT verify_denied_write",
            )

        connection.rollback()

    role_restricted = role[0] == EXPECTED_ROLE and not any(role[1:])
    rls_enabled = len(rls_rows) == len(SCOPED_TABLES) and all(
        enabled and not owned for _, enabled, owned in rls_rows
    )
    policies_complete = policy_tables == set(SCOPED_TABLES)
    select_scope_correct = all(select_grants.values()) and not any(forbidden_select.values())
    no_write_grants = not any(write_grants.values()) and denied_write
    empty_scope_isolated = all(empty_scope_results.values())
    known_scope_isolated = known_session_id is None or (
        all(known_scope_results.values()) and known_scope_has_cases
    )
    passed = all(
        (
            role_restricted,
            not can_create_in_public,
            not can_create_schema,
            not can_create_temp,
            not dangerous_membership,
            select_scope_correct,
            no_write_grants,
            rls_enabled,
            policies_complete,
            empty_scope_isolated,
            known_scope_isolated,
        )
    )
    return {
        "status": "PASS" if passed else "FAIL",
        **input_identity,
        "session_user": session_username,
        "current_user": current_username,
        "transaction_read_only": bool(transaction_read_only),
        "connected_role": role[0],
        "role_flags_restricted": role_restricted,
        "public_schema_create_denied": not can_create_in_public,
        "database_schema_create_denied": not can_create_schema,
        "temporary_schema_create_denied": not can_create_temp,
        "dangerous_role_membership_absent": not dangerous_membership,
        "approved_select_scope_only": select_scope_correct,
        "write_privileges_denied": no_write_grants,
        "rls_enabled_and_non_owner": rls_enabled,
        "session_policies_complete": policies_complete,
        "empty_session_scope_returns_no_rows": empty_scope_isolated,
        "known_session_scope_isolated": known_scope_isolated,
        "known_session_scope_has_cases": known_scope_has_cases,
    }


def main() -> None:
    dsn = ""
    admin_dsn = ""
    external_hostname = ""
    runtime_password = ""
    admin_parameters: dict[str, object] = {}
    try:
        if "--components" in sys.argv[1:]:
            admin_dsn = getpass.getpass("Internal resolveops_admin database URL (hidden): ").strip()
            external_hostname = getpass.getpass(
                "Render external database hostname (hidden): "
            ).strip()
            runtime_password = getpass.getpass("resolveops_mcp_runtime password (hidden): ")
            admin_parameters = build_admin_external_parameters(admin_dsn, external_hostname)
            known_session_id = load_known_session_id(admin_parameters)
            dsn = URL.create(
                "postgresql",
                username=EXPECTED_ROLE,
                password=runtime_password,
                host=str(admin_parameters["host"]),
                port=int(admin_parameters["port"]),
                database=str(admin_parameters["dbname"]),
                query={
                    "sslmode": "require",
                    "application_name": "resolveops-security-verification",
                },
            ).render_as_string(hide_password=False)
            result = verify(dsn, known_session_id)
        else:
            dsn = getpass.getpass("External resolveops_mcp_runtime database URL (hidden): ").strip()

        if "--inspect-url" in sys.argv[1:]:
            input_identity = inspect_connection_input(dsn)
            result = {
                "status": "PASS" if input_identity["input_identity_match"] else "FAIL",
                "category": (
                    "input_identity_verified"
                    if input_identity["input_identity_match"]
                    else "effective_connection_username_mismatch"
                ),
                **input_identity,
                "database_connection_attempted": False,
            }
        elif "--diagnose-role" in sys.argv[1:]:
            result = diagnose_role_transition(dsn)
        elif "--components" not in sys.argv[1:]:
            result = verify(dsn)
    except ConnectionUrlError as exc:
        result = {"status": "ERROR", "category": exc.category, "sqlstate": "unavailable"}
    except VerificationStageError as exc:
        result = classify_database_error(exc.cause, stage=exc.stage)
    except psycopg.Error as exc:
        result = classify_database_error(exc)
    except RuntimeError:
        result = {
            "status": "ERROR",
            "category": "database_verification_error",
            "sqlstate": "unavailable",
        }
    finally:
        dsn = ""
        admin_dsn = ""
        external_hostname = ""
        runtime_password = ""
        admin_parameters = {}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
