from dataclasses import replace
from pathlib import Path
from runpy import run_path

import pytest
from app.database_security import (
    MCP_RUNTIME_ROLE,
    MCPDatabaseSecurityError,
    MCPDatabaseSecuritySnapshot,
    assert_mcp_database_security,
)
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[2]
BOOTSTRAP = run_path(str(ROOT / "scripts/bootstrap_production_mcp_role.py"))
BootstrapError = BOOTSTRAP["BootstrapError"]
build_admin_external_parameters = BOOTSTRAP["build_admin_external_parameters"]
CLIPBOARD = run_path(str(ROOT / "scripts/copy_runtime_internal_database_url.py"))
build_runtime_internal_url = CLIPBOARD["build_runtime_internal_url"]


@pytest.fixture
def secure_snapshot() -> MCPDatabaseSecuritySnapshot:
    return MCPDatabaseSecuritySnapshot(
        session_user=MCP_RUNTIME_ROLE,
        current_user=MCP_RUNTIME_ROLE,
        transaction_read_only=True,
        role_superuser=False,
        role_createdb=False,
        role_createrole=False,
        role_replication=False,
        role_bypassrls=False,
        role_inherit=False,
        schema_create=False,
        database_create=False,
        database_temp=False,
        dangerous_membership=False,
        approved_select_complete=True,
        approved_write_present=False,
        denied_select_present=False,
        owns_protected_table=False,
        rls_complete=True,
    )


def test_secure_runtime_snapshot_is_accepted(
    secure_snapshot: MCPDatabaseSecuritySnapshot,
) -> None:
    assert_mcp_database_security(secure_snapshot, MCP_RUNTIME_ROLE)


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"session_user": "resolveops_admin"}, "identity"),
        ({"current_user": "resolveops_admin"}, "identity"),
        ({"transaction_read_only": False}, "transaction mode"),
        ({"role_createdb": True}, "role flags"),
        ({"role_createrole": True}, "role flags"),
        ({"role_bypassrls": True}, "role flags"),
        ({"role_inherit": True}, "role inheritance"),
        ({"schema_create": True}, "schema creation"),
        ({"database_create": True}, "schema creation"),
        ({"database_temp": True}, "schema creation"),
        ({"dangerous_membership": True}, "role membership"),
        ({"approved_select_complete": False}, "read scope"),
        ({"denied_select_present": True}, "read scope"),
        ({"approved_write_present": True}, "write scope"),
        ({"owns_protected_table": True}, "table ownership"),
        ({"rls_complete": False}, "row-level security"),
    ],
)
def test_runtime_validation_fails_closed_on_boundary_violation(
    secure_snapshot: MCPDatabaseSecuritySnapshot,
    changes: dict[str, object],
    reason: str,
) -> None:
    with pytest.raises(MCPDatabaseSecurityError, match=reason):
        assert_mcp_database_security(replace(secure_snapshot, **changes), MCP_RUNTIME_ROLE)


def test_least_privilege_migration_targets_only_runtime_role() -> None:
    migration = (
        ROOT / "backend/migrations/versions/9c42a6d1e8f0_restrict_mcp_runtime_role.py"
    ).read_text(encoding="utf-8")

    assert 'RUNTIME_ROLE = "resolveops_mcp_runtime"' in migration
    assert "ALTER POLICY" in migration
    assert "TO {RUNTIME_ROLE}" in migration
    assert "REVOKE SELECT ON {table_name} FROM {LEGACY_MANAGED_ROLE}" in migration
    assert "DROP ROLE" not in migration


def test_production_diagnostic_checks_active_transaction_read_only() -> None:
    diagnostic = (ROOT / "scripts/verify_production_database_security.py").read_text(
        encoding="utf-8"
    )

    assert "current_setting('transaction_read_only', true)" in diagnostic
    assert 'EXPECTED_ROLE = "resolveops_mcp_runtime"' in diagnostic
    assert '"known_session_scope_isolated"' in diagnostic
    assert '"--components"' in diagnostic


def test_production_migration_runner_pins_revision_and_shared_connection() -> None:
    runner = (ROOT / "scripts/apply_production_security_migration.py").read_text(encoding="utf-8")
    environment = (ROOT / "backend/migrations/env.py").read_text(encoding="utf-8")

    assert 'START_REVISION = "3ef75c6b8d48"' in runner
    assert 'TARGET_REVISION = "9c42a6d1e8f0"' in runner
    assert 'alembic_config.attributes["connection"] = connection' in runner
    assert 'config.attributes.get("connection")' in environment


def test_bootstrap_rebuilds_admin_connection_without_credential_url_output() -> None:
    parameters = build_admin_external_parameters(
        "postgresql://resolveops_admin:synthetic-secret@private-db/resolveops",
        "example.singapore-postgres.render.com",
    )

    assert parameters == {
        "user": "resolveops_admin",
        "password": "synthetic-secret",
        "host": "example.singapore-postgres.render.com",
        "port": 5432,
        "dbname": "resolveops",
        "sslmode": "require",
        "application_name": "resolveops-security-bootstrap",
    }


@pytest.mark.parametrize(
    "hostname",
    ["example.invalid", "https://example.render.com", "user@example.render.com"],
)
def test_bootstrap_rejects_non_render_or_non_hostname_targets(hostname: str) -> None:
    with pytest.raises(BootstrapError, match="invalid_external_hostname"):
        build_admin_external_parameters(
            "postgresql://resolveops_admin:synthetic-secret@private-db/resolveops",
            hostname,
        )


def test_runtime_internal_url_is_constructed_only_in_memory() -> None:
    runtime_url = build_runtime_internal_url(
        "postgresql://resolveops_admin:synthetic-admin@private-db/resolveops",
        "synthetic-runtime-password-with-more-than-32-characters",
    )
    parsed = make_url(runtime_url)

    assert parsed.username == "resolveops_mcp_runtime"
    assert parsed.password == "synthetic-runtime-password-with-more-than-32-characters"
    assert parsed.host == "private-db"
    assert parsed.database == "resolveops"
    assert parsed.query["sslmode"] == "require"
