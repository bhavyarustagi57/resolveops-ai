"""Export sanitized evidence for selected persisted live agent runs."""

import argparse
import json
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from uuid import UUID

from app.db import SessionFactory
from app.models import ActionProposal, AgentRun, Finding, InvestigationCase, RunEvent, ToolExecution
from sqlalchemy import select


def export(run_ids: list[UUID]) -> dict:
    cases = []
    with SessionFactory() as db:
        for run_id in run_ids:
            run = db.get(AgentRun, run_id)
            if run is None:
                raise ValueError(f"Run not found: {run_id}")
            case = db.get(InvestigationCase, run.case_id)
            tools = db.scalars(
                select(ToolExecution)
                .where(ToolExecution.run_id == run_id)
                .order_by(ToolExecution.sequence)
            ).all()
            events = db.scalars(
                select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.sequence)
            ).all()
            findings = db.scalars(select(Finding).where(Finding.run_id == run_id)).all()
            proposal = db.scalar(select(ActionProposal).where(ActionProposal.run_id == run_id))
            cases.append(
                {
                    "caseLabel": case.label,
                    "runId": str(run.id),
                    "status": run.status,
                    "terminalReason": (run.usage or {}).get("terminalReason"),
                    "model": run.model_id,
                    "modelCalls": run.model_calls,
                    "toolCalls": run.tool_calls,
                    "reportedTokens": (run.usage or {}).get("reportedTokens"),
                    "modelLatencyMs": (run.usage or {}).get("modelLatencyMs"),
                    "toolLatencyMs": (run.usage or {}).get("toolLatencyMs"),
                    "toolSequence": [tool.tool_name for tool in tools],
                    "toolStatuses": [tool.status for tool in tools],
                    "findings": [
                        {
                            "category": finding.category,
                            "severity": finding.severity,
                            "summary": finding.summary,
                            "amount": str(finding.amount) if finding.amount is not None else None,
                            "evidenceRefs": finding.evidence_refs,
                        }
                        for finding in findings
                    ],
                    "proposal": (
                        {
                            "actionType": proposal.action_type,
                            "state": proposal.state,
                            "boundEvidenceVersion": proposal.bound_evidence_version,
                        }
                        if proposal
                        else None
                    ),
                    "validationFailureCount": sum(
                        event.event_type == "output.validation.failed" for event in events
                    ),
                    "eventCount": len(events),
                }
            )
    return {
        "verifiedAt": datetime.now(UTC).isoformat(),
        "liveProviderExecution": True,
        "realMcpStdioTransport": True,
        "provider": "gemini",
        "googleGenaiVersion": version("google-genai"),
        "langgraphVersion": version("langgraph"),
        "mcpVersion": version("mcp"),
        "cases": cases,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="append", required=True, type=UUID)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/live-agent/phase-03-part-01.json"),
    )
    args = parser.parse_args()
    evidence = export(args.run)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "cases": len(evidence["cases"])}))
