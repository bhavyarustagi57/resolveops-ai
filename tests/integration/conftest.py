import os
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlparse

import pytest
from dotenv import dotenv_values
from sqlalchemy import create_engine, text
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
