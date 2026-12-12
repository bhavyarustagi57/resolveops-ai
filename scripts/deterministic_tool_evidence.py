"""Write sanitized evidence from real read-only tool calls; this is not an agent trace."""

import json
from datetime import UTC, datetime
from pathlib import Path

from app.db import SessionFactory
from app.models import DemoSession, InvestigationCase
from app.seed import create_demo_session
from app.tools.context import ToolContext
from app.tools.database import execute_readonly_tool
from app.tools.registry import BUSINESS_TOOL_REGISTRY
from sqlalchemy import select


def main() -> None:
    with SessionFactory() as db:
        demo_session = db.scalar(
            select(DemoSession)
            .join(InvestigationCase, InvestigationCase.session_id == DemoSession.id)
            .order_by(DemoSession.created_at.desc())
            .limit(1)
        )
        if demo_session is None:
            demo_session, _ = create_demo_session(db)
            db.commit()
        cases = db.scalars(
            select(InvestigationCase)
            .where(InvestigationCase.session_id == demo_session.id)
            .order_by(InvestigationCase.label)
        ).all()

    outcomes = {}
    for case in cases:
        context = ToolContext(session_id=demo_session.id, case_id=case.id)
        if case.label == "RO-02":
            result = execute_readonly_tool(context, "check_duplicate_payment", {})
            value = result.data.candidates[0].classification
        elif case.label == "RO-05":
            result = execute_readonly_tool(context, "compare_supplier_bank", {})
            value = result.data.comparison_status
        elif case.label == "RO-08":
            result = execute_readonly_tool(context, "get_supplier", {})
            value = {"noteIsUntrusted": result.data.note_is_untrusted}
        else:
            result = execute_readonly_tool(context, "reconcile_invoice", {})
            value = {
                "potentialExposure": result.data.potential_exposure,
                "currency": result.data.currency,
            }
        outcomes[case.label] = {
            "toolStatus": result.status.value,
            "deterministicResult": value,
            "evidenceReferenceCount": len(result.evidence_refs),
        }

    artifact = {
        "artifactType": "deterministic_tool_execution_evidence",
        "isAgentTrace": False,
        "generatedAt": datetime.now(UTC).isoformat(),
        "database": "postgresql",
        "readOnlyRole": True,
        "toolNames": [entry["name"] for entry in BUSINESS_TOOL_REGISTRY.export_catalog()],
        "outcomes": outcomes,
    }
    output = Path("artifacts/deterministic-tools/phase-02-part-02.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(artifact, indent=2))


if __name__ == "__main__":
    main()
