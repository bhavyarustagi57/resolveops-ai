from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import Connection, text

MCP_RUNTIME_ROLE = "resolveops_mcp_runtime"
MCP_SCOPED_TABLES = (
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
MCP_SELECT_TABLES = (*MCP_SCOPED_TABLES, "policy_documents")
MCP_DENIED_TABLES = (
    "demo_sessions",
    "agent_runs",
    "tool_executions",
    "run_events",
    "findings",
    "action_proposals",
    "approvals",
    "audit_events",
)


class MCPDatabaseSecurityError(RuntimeError):
    """The MCP database connection does not satisfy the least-privilege boundary."""


@dataclass(frozen=True, slots=True)
class MCPDatabaseSecuritySnapshot:
    session_user: str
    current_user: str
    transaction_read_only: bool
    role_superuser: bool
    role_createdb: bool
    role_createrole: bool
    role_replication: bool
    role_bypassrls: bool
    role_inherit: bool
    schema_create: bool
    database_create: bool
    database_temp: bool
    dangerous_membership: bool
    approved_select_complete: bool
    approved_write_present: bool
    denied_select_present: bool
    owns_protected_table: bool
    rls_complete: bool


def assert_mcp_database_security(
    snapshot: MCPDatabaseSecuritySnapshot,
    expected_role: str,
) -> None:
    failures: list[str] = []
    if snapshot.session_user != expected_role or snapshot.current_user != expected_role:
        failures.append("identity")
    if not snapshot.transaction_read_only:
        failures.append("transaction mode")
    if any(
        (
            snapshot.role_superuser,
            snapshot.role_createdb,
            snapshot.role_createrole,
            snapshot.role_replication,
            snapshot.role_bypassrls,
        )
    ):
        failures.append("role flags")
    if expected_role == MCP_RUNTIME_ROLE and snapshot.role_inherit:
        failures.append("role inheritance")
    if snapshot.schema_create or snapshot.database_create:
        failures.append("schema creation")
    if expected_role == MCP_RUNTIME_ROLE and snapshot.database_temp:
        failures.append("schema creation")
    if snapshot.dangerous_membership:
        failures.append("role membership")
    if not snapshot.approved_select_complete or snapshot.denied_select_present:
        failures.append("read scope")
    if snapshot.approved_write_present:
        failures.append("write scope")
    if snapshot.owns_protected_table:
        failures.append("table ownership")
    if not snapshot.rls_complete:
        failures.append("row-level security")
    if failures:
        raise MCPDatabaseSecurityError(
            "MCP database security validation failed: " + ", ".join(failures)
        )


def inspect_mcp_database_security(
    connection: Connection,
    expected_role: str,
) -> MCPDatabaseSecuritySnapshot:
    identity = connection.execute(
        text(
            """
            SELECT session_user, current_user,
                   current_setting('transaction_read_only', true) = 'on' AS read_only
            """
        )
    ).one()
    role = connection.execute(
        text(
            """
            SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication,
                   rolbypassrls, rolinherit
            FROM pg_roles WHERE rolname = :expected_role
            """
        ),
        {"expected_role": expected_role},
    ).one_or_none()
    if role is None:
        raise MCPDatabaseSecurityError("MCP database security validation failed: role missing")

    schema_create = bool(
        connection.scalar(
            text("SELECT has_schema_privilege(:role, 'public', 'CREATE')"),
            {"role": expected_role},
        )
    )
    database_temp = bool(
        connection.scalar(
            text("SELECT has_database_privilege(:role, current_database(), 'TEMPORARY')"),
            {"role": expected_role},
        )
    )
    database_create = bool(
        connection.scalar(
            text("SELECT has_database_privilege(:role, current_database(), 'CREATE')"),
            {"role": expected_role},
        )
    )
    dangerous_membership = bool(
        connection.scalar(
            text(
                """
                SELECT EXISTS (
                  SELECT 1
                  FROM pg_roles AS candidate
                  WHERE candidate.rolname <> :expected_role
                    AND (
                      candidate.rolsuper OR candidate.rolcreatedb OR candidate.rolcreaterole
                      OR candidate.rolreplication OR candidate.rolbypassrls
                      OR candidate.oid IN (
                        SELECT DISTINCT c.relowner
                        FROM pg_class AS c
                        JOIN pg_namespace AS n ON n.oid = c.relnamespace
                        WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p')
                      )
                    )
                    AND (
                      pg_has_role(:expected_role, candidate.rolname, 'USAGE')
                      OR pg_has_role(:expected_role, candidate.rolname, 'SET')
                    )
                )
                """
            ),
            {"expected_role": expected_role},
        )
    )

    approved_select_complete = True
    approved_write_present = False
    owns_protected_table = False
    for table_name in MCP_SELECT_TABLES:
        relation = f"public.{table_name}"
        privileges = connection.execute(
            text(
                """
                SELECT to_regclass(:relation) IS NOT NULL,
                       has_table_privilege(:role, :relation, 'SELECT'),
                       has_table_privilege(
                         :role, :relation,
                         'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'
                       ),
                       EXISTS (
                         SELECT 1 FROM pg_class AS c
                         JOIN pg_namespace AS n ON n.oid = c.relnamespace
                         WHERE n.nspname = 'public' AND c.relname = :table_name
                           AND pg_get_userbyid(c.relowner) = :role
                       )
                """
            ),
            {"relation": relation, "role": expected_role, "table_name": table_name},
        ).one()
        exists, can_select, can_write, owns_table = privileges
        approved_select_complete &= bool(exists and can_select)
        approved_write_present |= bool(can_write)
        owns_protected_table |= bool(owns_table)

    denied_select_present = False
    for table_name in MCP_DENIED_TABLES:
        relation = f"public.{table_name}"
        can_select = connection.scalar(
            text(
                """
                SELECT to_regclass(:relation) IS NOT NULL
                   AND has_table_privilege(:role, :relation, 'SELECT')
                """
            ),
            {"relation": relation, "role": expected_role},
        )
        denied_select_present |= bool(can_select)

    rls_complete = True
    for table_name in MCP_SCOPED_TABLES:
        rls_status = connection.execute(
            text(
                """
                SELECT c.relrowsecurity,
                       EXISTS (
                         SELECT 1 FROM pg_policies AS p
                         WHERE p.schemaname = 'public' AND p.tablename = :table_name
                           AND p.cmd = 'SELECT'
                           AND CAST(:role AS name) = ANY(p.roles)
                           AND p.qual LIKE '%app.demo_session_id%'
                           AND p.qual LIKE '%session_id%'
                       )
                FROM pg_class AS c
                JOIN pg_namespace AS n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public' AND c.relname = :table_name
                """
            ),
            {"role": expected_role, "table_name": table_name},
        ).one_or_none()
        rls_complete &= bool(rls_status and all(rls_status))

    return MCPDatabaseSecuritySnapshot(
        session_user=str(identity[0]),
        current_user=str(identity[1]),
        transaction_read_only=bool(identity[2]),
        role_superuser=bool(role[0]),
        role_createdb=bool(role[1]),
        role_createrole=bool(role[2]),
        role_replication=bool(role[3]),
        role_bypassrls=bool(role[4]),
        role_inherit=bool(role[5]),
        schema_create=schema_create,
        database_create=database_create,
        database_temp=database_temp,
        dangerous_membership=dangerous_membership,
        approved_select_complete=approved_select_complete,
        approved_write_present=approved_write_present,
        denied_select_present=denied_select_present,
        owns_protected_table=owns_protected_table,
        rls_complete=rls_complete,
    )


def validate_mcp_database_security(connection: Connection, expected_role: str) -> None:
    assert_mcp_database_security(
        inspect_mcp_database_security(connection, expected_role), expected_role
    )


def validate_mcp_transaction_identity(connection: Connection, expected_role: str) -> None:
    session_user, current_user, read_only = connection.execute(
        text(
            """
            SELECT session_user, current_user,
                   current_setting('transaction_read_only', true) = 'on'
            """
        )
    ).one()
    if session_user != expected_role or current_user != expected_role or not read_only:
        raise MCPDatabaseSecurityError("MCP transaction identity validation failed")
