"""Apply only the approved production MCP security migration using hidden inputs."""

from __future__ import annotations

import getpass
import json
from pathlib import Path
from runpy import run_path

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = run_path(str(ROOT / "scripts/bootstrap_production_mcp_role.py"))
BootstrapError = BOOTSTRAP["BootstrapError"]
build_admin_external_parameters = BOOTSTRAP["build_admin_external_parameters"]
error_result = BOOTSTRAP["error_result"]

START_REVISION = "3ef75c6b8d48"
TARGET_REVISION = "9c42a6d1e8f0"
ADMIN_ROLE = "resolveops_admin"


class MigrationPreconditionError(RuntimeError):
    def __init__(self, category: str, stage: str) -> None:
        super().__init__(category)
        self.category = category
        self.stage = stage


def migration_error_result(exc: BaseException, stage: str) -> dict[str, object]:
    original = getattr(exc, "orig", None)
    sqlstate = getattr(original, "sqlstate", None)
    return {
        "status": "ERROR",
        "category": "migration_execution_failure",
        "stage": stage,
        "sqlstate": sqlstate or "unavailable",
    }


def apply_migration(connection_parameters: dict[str, object]) -> dict[str, object]:
    database_url = URL.create(
        "postgresql+psycopg",
        username=str(connection_parameters["user"]),
        password=str(connection_parameters["password"]),
        host=str(connection_parameters["host"]),
        port=int(connection_parameters["port"]),
        database=str(connection_parameters["dbname"]),
        query={
            "sslmode": str(connection_parameters["sslmode"]),
            "application_name": "resolveops-security-migration",
        },
    )
    engine = create_engine(database_url, poolclass=NullPool, pool_pre_ping=True)
    try:
        with engine.begin() as connection:
            session_user, current_user = connection.execute(
                text("SELECT session_user, current_user")
            ).one()
            if session_user != ADMIN_ROLE or current_user != ADMIN_ROLE:
                raise MigrationPreconditionError(
                    "administrator_identity_mismatch", "authenticated_identity"
                )
            current_revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
            if current_revision != START_REVISION:
                raise MigrationPreconditionError("unexpected_start_revision", "revision_precheck")

            alembic_config = Config(str(ROOT / "alembic.ini"))
            alembic_config.set_main_option("script_location", str(ROOT / "backend/migrations"))
            alembic_config.set_main_option("prepend_sys_path", str(ROOT / "backend"))
            alembic_config.attributes["connection"] = connection
            command.upgrade(alembic_config, TARGET_REVISION)

            applied_revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
            if applied_revision != TARGET_REVISION:
                raise MigrationPreconditionError(
                    "target_revision_not_recorded", "revision_postcheck"
                )
        return {
            "status": "MIGRATED",
            "from_revision": START_REVISION,
            "to_revision": TARGET_REVISION,
        }
    finally:
        engine.dispose()


def main() -> None:
    admin_dsn = getpass.getpass("Internal resolveops_admin database URL (hidden): ").strip()
    external_hostname = getpass.getpass("Render external database hostname (hidden): ").strip()
    try:
        connection_parameters = build_admin_external_parameters(admin_dsn, external_hostname)
        result = apply_migration(connection_parameters)
    except BootstrapError as exc:
        result = error_result(exc)
    except MigrationPreconditionError as exc:
        result = {
            "status": "ERROR",
            "category": exc.category,
            "stage": exc.stage,
            "sqlstate": "unavailable",
        }
    except SQLAlchemyError as exc:
        result = migration_error_result(exc, "migration_execution")
    finally:
        admin_dsn = ""
        external_hostname = ""
        connection_parameters = {}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
