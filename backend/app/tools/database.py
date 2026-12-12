from contextlib import contextmanager
from functools import lru_cache
from typing import Any
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.tools.context import ToolContext
from app.tools.registry import BUSINESS_TOOL_REGISTRY


def create_readonly_tool_session_factory(
    database_url: str,
    **engine_options: Any,
) -> sessionmaker[Session]:
    engine = create_engine(database_url, pool_pre_ping=True, **engine_options)
    return sessionmaker(bind=engine, expire_on_commit=False)


@lru_cache
def get_readonly_tool_session_factory() -> sessionmaker[Session]:
    database_url = get_settings().mcp_readonly_database_url
    if not database_url:
        raise RuntimeError("MCP_READONLY_DATABASE_URL is required for tool execution")
    return create_readonly_tool_session_factory(database_url)


@contextmanager
def readonly_tool_session(factory: sessionmaker[Session], session_id: UUID):
    with factory() as db, db.begin():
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
):
    factory = session_factory or get_readonly_tool_session_factory()
    with readonly_tool_session(factory, context.session_id) as db:
        return BUSINESS_TOOL_REGISTRY.execute(db, context, name, arguments)
