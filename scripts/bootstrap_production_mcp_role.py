"""Create the independent production MCP LOGIN role using hidden inputs."""

from __future__ import annotations

import getpass
import json
import re
import sys
from typing import Any
from urllib.parse import parse_qsl, unquote, urlsplit

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict

ADMIN_ROLE = "resolveops_admin"
RUNTIME_ROLE = "resolveops_mcp_runtime"


class BootstrapError(RuntimeError):
    def __init__(self, category: str, stage: str) -> None:
        super().__init__(category)
        self.category = category
        self.stage = stage


class BootstrapDatabaseError(RuntimeError):
    def __init__(self, stage: str, cause: psycopg.Error) -> None:
        super().__init__(stage)
        self.stage = stage
        self.cause = cause


def execute_stage(
    cursor: psycopg.Cursor[Any], stage: str, query: Any, params: object | None = None
) -> None:
    try:
        cursor.execute(query, params)
    except psycopg.Error as exc:
        raise BootstrapDatabaseError(stage, exc) from None


def connect_admin(parameters: dict[str, object]) -> psycopg.Connection[Any]:
    try:
        return psycopg.connect(**parameters, connect_timeout=15)
    except psycopg.Error as exc:
        raise BootstrapDatabaseError("connection", exc) from None


def error_result(exc: BootstrapError | BootstrapDatabaseError) -> dict[str, object]:
    if isinstance(exc, BootstrapError):
        return {
            "status": "ERROR",
            "category": exc.category,
            "stage": exc.stage,
            "sqlstate": "unavailable",
        }
    sqlstate = exc.cause.sqlstate
    if sqlstate and sqlstate.startswith("28"):
        category = "authentication_failure"
    elif exc.stage == "connection":
        category = "connection_failure"
    elif exc.stage == "create_role" and sqlstate == "42501":
        category = "insufficient_create_role_privileges"
    else:
        category = "sql_execution_failure"
    return {
        "status": "ERROR",
        "category": category,
        "stage": exc.stage,
        "sqlstate": sqlstate or "unavailable",
    }


def build_admin_external_parameters(internal_dsn: str, external_hostname: str) -> dict[str, object]:
    try:
        parsed = urlsplit(internal_dsn)
        connection_parameters = conninfo_to_dict(internal_dsn)
    except (ValueError, psycopg.Error) as exc:
        raise BootstrapError("invalid_administrator_url", "input_validation") from exc
    parsed_user = unquote(parsed.username or "")
    effective_user = connection_parameters.get("user", "")
    forbidden = {"user", "role", "options", "service", "servicefile", "passfile"}
    query_keys = {key.lower() for key, _value in parse_qsl(parsed.query, keep_blank_values=True)}
    if (
        parsed.scheme not in {"postgres", "postgresql"}
        or parsed_user != ADMIN_ROLE
        or effective_user != ADMIN_ROLE
        or forbidden.intersection(query_keys)
    ):
        raise BootstrapError("invalid_administrator_url", "input_validation")
    hostname = external_hostname.strip().lower().rstrip(".")
    if (
        not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", hostname)
        or not hostname.endswith(".render.com")
        or "/" in hostname
        or "@" in hostname
        or ":" in hostname
    ):
        raise BootstrapError("invalid_external_hostname", "hostname_validation")
    password = connection_parameters.get("password")
    database_name = connection_parameters.get("dbname")
    if not password or not database_name:
        raise BootstrapError("invalid_administrator_url", "input_validation")
    return {
        "user": ADMIN_ROLE,
        "password": password,
        "host": hostname,
        "port": 5432,
        "dbname": database_name,
        "sslmode": "require",
        "application_name": "resolveops-security-bootstrap",
    }


def create_runtime_role(
    admin_connection_parameters: dict[str, object], runtime_password: str
) -> None:
    if len(runtime_password) < 32:
        raise BootstrapError("invalid_runtime_password", "password_validation")

    with connect_admin(admin_connection_parameters) as connection:  # noqa: SIM117
        with connection.cursor() as cursor:
            execute_stage(cursor, "authenticated_identity", "SELECT session_user, current_user")
            session_user, current_user = cursor.fetchone()
            if session_user != ADMIN_ROLE or current_user != ADMIN_ROLE:
                raise BootstrapError("administrator_identity_mismatch", "authenticated_identity")
            execute_stage(
                cursor,
                "role_precheck",
                "SELECT 1 FROM pg_roles WHERE rolname = %s",
                (RUNTIME_ROLE,),
            )
            if cursor.fetchone() is not None:
                raise BootstrapError("runtime_role_exists", "role_precheck")

            execute_stage(
                cursor,
                "create_role",
                sql.SQL(
                    """
                    CREATE ROLE {} WITH LOGIN PASSWORD {}
                      NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT
                      NOREPLICATION NOBYPASSRLS
                    """
                ).format(sql.Identifier(RUNTIME_ROLE), sql.Literal(runtime_password)),
            )
            execute_stage(
                cursor,
                "configure_role_defaults",
                sql.SQL("ALTER ROLE {} SET default_transaction_read_only = on").format(
                    sql.Identifier(RUNTIME_ROLE)
                ),
            )
            execute_stage(cursor, "database_scope", "SELECT current_database()")
            database_name = cursor.fetchone()[0]
            execute_stage(
                cursor,
                "revoke_database_privileges",
                sql.SQL("REVOKE ALL ON DATABASE {} FROM {}").format(
                    sql.Identifier(database_name), sql.Identifier(RUNTIME_ROLE)
                ),
            )
            execute_stage(
                cursor,
                "grant_database_connect",
                sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                    sql.Identifier(database_name), sql.Identifier(RUNTIME_ROLE)
                ),
            )
            execute_stage(
                cursor,
                "revoke_schema_privileges",
                sql.SQL("REVOKE ALL ON SCHEMA public FROM {}").format(sql.Identifier(RUNTIME_ROLE)),
            )
            execute_stage(
                cursor,
                "revoke_table_privileges",
                sql.SQL("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {}").format(
                    sql.Identifier(RUNTIME_ROLE)
                ),
            )
            execute_stage(
                cursor,
                "revoke_sequence_privileges",
                sql.SQL("REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {}").format(
                    sql.Identifier(RUNTIME_ROLE)
                ),
            )


def diagnose_bootstrap_state(
    admin_connection_parameters: dict[str, object],
) -> dict[str, object]:
    with connect_admin(admin_connection_parameters) as connection:
        connection.read_only = True
        with connection.cursor() as cursor:
            execute_stage(
                cursor,
                "authenticated_identity",
                """
                SELECT session_user, current_user,
                       current_setting('transaction_read_only', true) = 'on'
                """,
            )
            session_user, current_user, read_only = cursor.fetchone()
            if session_user != ADMIN_ROLE or current_user != ADMIN_ROLE:
                raise BootstrapError("administrator_identity_mismatch", "authenticated_identity")
            execute_stage(
                cursor,
                "runtime_role_state",
                """
                SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolinherit,
                       rolreplication, rolbypassrls,
                       COALESCE('default_transaction_read_only=on' = ANY(rolconfig), false),
                       (SELECT count(*) FROM pg_auth_members WHERE member = pg_roles.oid)
                FROM pg_roles WHERE rolname = %s
                """,
                (RUNTIME_ROLE,),
            )
            role = cursor.fetchone()
            connection.rollback()
    if role is None:
        return {
            "status": "PASS",
            "category": "runtime_role_absent",
            "stage": "runtime_role_state",
            "sqlstate": "unavailable",
            "diagnostic_transaction_read_only": bool(read_only),
            "partial_changes_from_failed_attempt": False,
        }
    return {
        "status": "PASS",
        "category": "runtime_role_present",
        "stage": "runtime_role_state",
        "sqlstate": "unavailable",
        "diagnostic_transaction_read_only": bool(read_only),
        "runtime_role_can_login": bool(role[0]),
        "runtime_role_flags_restricted": not any(role[1:7]),
        "runtime_role_noinherit": not bool(role[4]),
        "runtime_role_default_read_only": bool(role[7]),
        "runtime_role_membership_count": int(role[8]),
        "partial_changes_from_failed_attempt": False,
    }


def main() -> None:
    admin_dsn = getpass.getpass("Internal resolveops_admin database URL (hidden): ").strip()
    external_hostname = getpass.getpass("Render external database hostname (hidden): ").strip()
    diagnose_only = "--diagnose" in sys.argv[1:]
    password = ""
    confirmation = ""
    connection_parameters: dict[str, object] = {}
    try:
        connection_parameters = build_admin_external_parameters(admin_dsn, external_hostname)
        if diagnose_only:
            result = diagnose_bootstrap_state(connection_parameters)
        else:
            password = getpass.getpass("New resolveops_mcp_runtime password (hidden): ")
            confirmation = getpass.getpass("Confirm runtime password (hidden): ")
            if password != confirmation:
                raise BootstrapError("password_confirmation_mismatch", "password_validation")
            create_runtime_role(connection_parameters, password)
            result = {"status": "CREATED", "role": RUNTIME_ROLE}
    except (BootstrapError, BootstrapDatabaseError) as exc:
        result = error_result(exc)
    finally:
        admin_dsn = ""
        external_hostname = ""
        connection_parameters = {}
        password = ""
        confirmation = ""
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
