import os
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlparse

import pytest
from dotenv import dotenv_values
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

ROOT = Path(__file__).resolve().parents[2]
LOCAL_ENV = dotenv_values(ROOT / ".env")
TEST_DATABASE_URL = LOCAL_ENV.get("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is required for integration tests")
if not urlparse(TEST_DATABASE_URL.replace("postgresql+psycopg", "postgresql")).path.endswith(
    "/resolveops_test"
):
    raise RuntimeError("Integration tests refuse to use a non-test database")

os.environ["APP_ENV"] = "testing"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

MCP_DATABASE_URL = LOCAL_ENV.get("MCP_READONLY_DATABASE_URL")
if not MCP_DATABASE_URL:
    raise RuntimeError("MCP_READONLY_DATABASE_URL is required for integration tests")
# Compose creates the independent runtime role with the same local-only MCP
# password. Always exercise the hardened role and the isolated test database,
# regardless of a developer's older ignored .env values.
runtime_test_url = make_url(MCP_DATABASE_URL).set(
    username="resolveops_mcp_runtime",
    database="resolveops_test",
)
os.environ["MCP_READONLY_DATABASE_URL"] = runtime_test_url.render_as_string(hide_password=False)
os.environ["MCP_DATABASE_ROLE"] = "resolveops_mcp_runtime"

ENGINE = create_engine(TEST_DATABASE_URL)
SessionFactory = sessionmaker(bind=ENGINE, expire_on_commit=False)


@pytest.fixture()
def db_session() -> Iterator[Session]:
    with SessionFactory() as session:
        yield session
        session.rollback()
    with ENGINE.begin() as connection:
        table_names = connection.execute(
            text(
                "SELECT tablename FROM pg_tables "
                "WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
            )
        ).scalars()
        quoted = ", ".join(f'"{name}"' for name in table_names)
        if quoted:
            connection.execute(text(f"TRUNCATE TABLE {quoted} RESTART IDENTITY CASCADE"))
