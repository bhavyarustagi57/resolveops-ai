from contextlib import contextmanager
from functools import lru_cache
from typing import Any
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.database_security import (
    validate_mcp_database_security,
    validate_mcp_transaction_identity,
)
from app.tools.context import ToolContext
from app.tools.registry import BUSINESS_TOOL_REGISTRY


def create_readonly_tool_session_factory(
    database_url: str,
    expected_role: str | None = None,
    **engine_options: Any,
) -> sessionmaker[Session]:
    role = expected_role or make_url(database_url).username
    if not role:
        raise RuntimeError("MCP database role is required")
    engine = create_engine(database_url, pool_pre_ping=True, **engine_options)
    try:
        with engine.connect() as connection, connection.begin():
            connection.exec_driver_sql("SET TRANSACTION READ ONLY")
            validate_mcp_database_security(connection, role)
    except Exception:
        engine.dispose()
        raise
    return sessionmaker(bind=engine, expire_on_commit=False)


@lru_cache
def get_readonly_tool_session_factory() -> sessionmaker[Session]:
    database_url = get_settings().mcp_readonly_database_url
    if not database_url:
        raise RuntimeError("MCP_READONLY_DATABASE_URL is required for tool execution")
    return create_readonly_tool_session_factory(
        database_url, expected_role=get_settings().mcp_database_role
    )


@contextmanager
def readonly_tool_session(
    factory: sessionmaker[Session], session_id: UUID, expected_role: str | None = None
):
    role = expected_role or factory.kw["bind"].url.username
    if not role:
        raise RuntimeError("MCP database role is required")
    with factory() as db, db.begin():
        db.execute(text("SET TRANSACTION READ ONLY"))
        validate_mcp_transaction_identity(db.connection(), role)
        db.execute(
            text("SELECT set_config('app.demo_session_id', :session_id, true)"),
            {"session_id": str(session_id)},
        )
        yield db


def execute_readonly_tool(
    context: ToolContext,
    name: str,
    arguments: dict,
    *,
    session_factory: sessionmaker[Session] | None = None,
    expected_role: str | None = None,
):
    factory = session_factory or get_readonly_tool_session_factory()
    with readonly_tool_session(factory, context.session_id, expected_role) as db:
        return BUSINESS_TOOL_REGISTRY.execute(db, context, name, arguments)
