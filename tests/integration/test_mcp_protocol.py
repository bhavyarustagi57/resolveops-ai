import sys
from pathlib import Path

import pytest
from app.config import get_settings
from app.models import InvestigationCase
from app.seed import create_demo_session
from mcp import Client, StdioServerParameters, stdio_client
from sqlalchemy import select
from sqlalchemy.orm import Session

pytestmark = pytest.mark.integration
ROOT = Path(__file__).resolve().parents[2]


def _test_readonly_url() -> str:
    configured = get_settings().mcp_readonly_database_url
    assert configured is not None
    return configured.rsplit("/", 1)[0] + "/resolveops_test"


def _server(context) -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_server"],
        cwd=ROOT,
        env={
            "PYTHONPATH": str(ROOT / "backend"),
            "RESOLVEOPS_MCP_SESSION_ID": str(context.session_id),
            "RESOLVEOPS_MCP_CASE_ID": str(context.case_id),
            "RESOLVEOPS_MCP_DATABASE_URL": _test_readonly_url(),
            "RESOLVEOPS_MCP_EXPECTED_ROLE": get_settings().mcp_database_role,
        },
    )


def _seed_context(db_session: Session, label: str):
    demo_session, _ = create_demo_session(db_session)
    db_session.commit()
    case = db_session.scalar(
        select(InvestigationCase).where(
            InvestigationCase.session_id == demo_session.id,
            InvestigationCase.label == label,
        )
    )
    assert case is not None

    from app.tools.context import ToolContext

    return ToolContext(session_id=demo_session.id, case_id=case.id)


@pytest.mark.anyio
async def test_stdio_mcp_initializes_discovers_and_calls_all_approved_tools(
    db_session: Session,
) -> None:
    context = _seed_context(db_session, "RO-01")

    async with Client(stdio_client(_server(context)), cache=None, mode="legacy") as client:
        protocol_version = client.protocol_version
        discovered = await client.list_tools()
        names = {tool.name for tool in discovered.tools}
        result = await client.call_tool("reconcile_invoice", {})

    assert protocol_version is not None
    assert len(names) == 11
    assert names == {
        "get_invoice_context",
        "get_purchase_order",
        "get_goods_receipts",
        "get_supplier",
        "get_payment_history",
        "search_historical_invoices",
        "get_evidence_record",
        "reconcile_invoice",
        "check_duplicate_payment",
        "compare_supplier_bank",
        "search_procurement_policies",
    }
    assert all(tool.input_schema.get("additionalProperties") is False for tool in discovered.tools)
    assert all(tool.output_schema is not None for tool in discovered.tools)
    assert result.is_error is False
    assert result.structured_content["status"] == "SUCCESS"
    assert result.structured_content["data"]["potential_exposure"] == "500000.00"


@pytest.mark.anyio
async def test_stdio_mcp_rejects_invalid_arguments_and_unknown_tools(
    db_session: Session,
) -> None:
    context = _seed_context(db_session, "RO-04")

    async with Client(stdio_client(_server(context)), cache=None, mode="legacy") as client:
        invalid = await client.call_tool("get_invoice_context", {"session_id": "attacker"})
        unknown = await client.call_tool("execute_sql", {"sql": "SELECT 1"})

    assert invalid.is_error is False
    assert invalid.structured_content["status"] == "INVALID_INPUT"
    assert unknown.is_error is True
    assert "not allowlisted" in unknown.content[0].text.lower()
