"""Run one authorized live investigation from the developer command line."""

import argparse
import asyncio
import json

from app.agent.provider import GeminiModelProvider
from app.agent.redaction import redact_sensitive
from app.agent.runtime import RunLimits
from app.agent.service import execute_investigation
from app.config import get_settings
from app.db import SessionFactory
from app.models import InvestigationCase
from app.seed import create_demo_session
from app.tools.context import ToolContext
from sqlalchemy import select


async def main(case_label: str) -> dict:
    settings = get_settings()
    if settings.gemini_api_key is None or not settings.llm_model.strip():
        raise RuntimeError("Gemini provider configuration is incomplete")
    if settings.mcp_readonly_database_url is None:
        raise RuntimeError("MCP read-only database configuration is incomplete")

    with SessionFactory.begin() as db:
        demo_session, _ = create_demo_session(db)
        case = db.scalar(
            select(InvestigationCase).where(
                InvestigationCase.session_id == demo_session.id,
                InvestigationCase.label == case_label,
            )
        )
        if case is None:
            raise ValueError("Unknown synthetic case label")
        context = ToolContext(session_id=demo_session.id, case_id=case.id)
        evidence_version = case.evidence_version

    provider = GeminiModelProvider(
        settings.gemini_api_key.get_secret_value(),
        settings.llm_model.strip(),
        max_output_tokens=settings.model_max_output_tokens,
    )
    state = await execute_investigation(
        context=context,
        evidence_version=evidence_version,
        objective=(
            "Investigate this authorized procurement exception and recommend a safe next step."
        ),
        provider=provider,
        database_factory=SessionFactory,
        readonly_database_url=settings.mcp_readonly_database_url,
        limits=RunLimits(
            max_model_calls=settings.run_max_model_calls,
            max_tool_calls=settings.run_max_tool_calls,
            max_reported_tokens=settings.run_max_reported_tokens,
            timeout_seconds=settings.run_timeout_seconds,
        ),
    )
    return redact_sensitive(
        {
            "runId": state["run_id"],
            "caseLabel": case_label,
            "terminalStatus": state["terminal_status"],
            "terminalReason": state["terminal_reason"],
            "modelCalls": state["model_calls"],
            "toolCalls": state["tool_calls"],
            "reportedTokens": state["reported_tokens"],
            "modelLatencyMs": state["model_latency_ms"],
            "toolLatencyMs": state["tool_latency_ms"],
            "toolSequence": [item["tool"] for item in state["tool_history"]],
            "output": state["output"].model_dump(mode="json") if state["output"] else None,
        }
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--case", required=True, choices=[f"RO-{number:02d}" for number in range(1, 9)]
    )
    args = parser.parse_args()
    print(json.dumps(asyncio.run(main(args.case)), indent=2))
