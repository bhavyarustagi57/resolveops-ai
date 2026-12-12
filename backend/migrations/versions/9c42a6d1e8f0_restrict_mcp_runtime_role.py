"""restrict MCP access to an independent runtime role

Revision ID: 9c42a6d1e8f0
Revises: 3ef75c6b8d48
Create Date: 2026-12-12 00:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "9c42a6d1e8f0"
down_revision: str | Sequence[str] | None = "3ef75c6b8d48"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RUNTIME_ROLE = "resolveops_mcp_runtime"
LEGACY_MANAGED_ROLE = "resolveops_mcp"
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
DENIED_TABLES = (
    "demo_sessions",
    "agent_runs",
    "tool_executions",
    "run_events",
    "findings",
    "action_proposals",
    "approvals",
    "audit_events",
)


def upgrade() -> None:
    op.execute(
        f"""
        DO $$
        BEGIN
          IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{RUNTIME_ROLE}') THEN
            RAISE EXCEPTION 'required MCP runtime role is missing';
          END IF;
        END
        $$
        """
    )
    op.execute(f"REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {RUNTIME_ROLE}")
    op.execute(f"REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {RUNTIME_ROLE}")
    op.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
    op.execute(f"REVOKE CREATE ON SCHEMA public FROM {RUNTIME_ROLE}")
    op.execute(
        """
        DO $$
        BEGIN
          EXECUTE format('REVOKE TEMPORARY ON DATABASE %I FROM PUBLIC', current_database());
        END
        $$
        """
    )
    op.execute(f"GRANT USAGE ON SCHEMA public TO {RUNTIME_ROLE}")
    op.execute(f"GRANT SELECT ON policy_documents TO {RUNTIME_ROLE}")
    op.execute(f"REVOKE SELECT ON policy_documents FROM {LEGACY_MANAGED_ROLE}")
    for table_name in SCOPED_TABLES:
        op.execute(f"ALTER POLICY {table_name}_mcp_session_read ON {table_name} TO {RUNTIME_ROLE}")
        op.execute(f"GRANT SELECT ON {table_name} TO {RUNTIME_ROLE}")
        op.execute(f"REVOKE SELECT ON {table_name} FROM {LEGACY_MANAGED_ROLE}")
    for table_name in DENIED_TABLES:
        op.execute(f"REVOKE ALL ON {table_name} FROM {RUNTIME_ROLE}")


def downgrade() -> None:
    op.execute(f"GRANT USAGE ON SCHEMA public TO {LEGACY_MANAGED_ROLE}")
    op.execute(f"GRANT SELECT ON policy_documents TO {LEGACY_MANAGED_ROLE}")
    for table_name in SCOPED_TABLES:
        op.execute(
            f"ALTER POLICY {table_name}_mcp_session_read ON {table_name} TO {LEGACY_MANAGED_ROLE}"
        )
        op.execute(f"GRANT SELECT ON {table_name} TO {LEGACY_MANAGED_ROLE}")
        op.execute(f"REVOKE SELECT ON {table_name} FROM {RUNTIME_ROLE}")
    op.execute(f"REVOKE SELECT ON policy_documents FROM {RUNTIME_ROLE}")
    op.execute(f"REVOKE USAGE ON SCHEMA public FROM {RUNTIME_ROLE}")
