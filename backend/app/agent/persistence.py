import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.agent.contracts import ActionCategory
from app.agent.redaction import redact_sensitive
from app.agent.runtime import AgentState
from app.models import ActionProposal, AgentRun, Finding, RunEvent, ToolExecution
from app.services.actions import proposal_digest


class DatabaseEventSink:
    """Persist sanitized, ordered run events while exposing the Prompt 5 event interface."""

    def __init__(
        self,
        factory: sessionmaker[Session],
        *,
        run_id: UUID,
        session_id: UUID,
        case_id: UUID,
        evidence_version: int,
        model_id: str,
        create_run: bool = True,
    ) -> None:
        self.factory = factory
        self.run_id = run_id
        self.session_id = session_id
        self.case_id = case_id
        self.sequence = 0
        with factory.begin() as db:
            if create_run:
                db.add(
                    AgentRun(
                        id=run_id,
                        session_id=session_id,
                        case_id=case_id,
                        base_evidence_version=evidence_version,
                        status="RUNNING",
                        model_id=model_id,
                        model_calls=0,
                        tool_calls=0,
                        usage=None,
                    )
                )
            else:
                run = db.scalar(
                    select(AgentRun)
                    .where(
                        AgentRun.id == run_id,
                        AgentRun.session_id == session_id,
                    )
                    .with_for_update()
                )
                if run is None:
                    raise RuntimeError("Prepared agent run was not found")
                run.status = "RUNNING"
                self.sequence = (
                    db.scalar(
                        select(func.coalesce(func.max(RunEvent.sequence), 0)).where(
                            RunEvent.run_id == run_id
                        )
                    )
                    or 0
                )

    def emit(self, event_type: str, payload: dict[str, Any]) -> None:
        self.sequence += 1
        safe_payload = json.loads(json.dumps(redact_sensitive(payload), default=str))
        with self.factory.begin() as db:
            db.add(
                RunEvent(
                    id=uuid4(),
                    session_id=self.session_id,
                    run_id=self.run_id,
                    sequence=self.sequence,
                    event_type=event_type,
                    payload=safe_payload,
                )
            )
            if event_type == "mcp.call.completed":
                db.add(
                    ToolExecution(
                        id=uuid4(),
                        session_id=self.session_id,
                        run_id=self.run_id,
                        sequence=int(payload["call"]),
                        schema_version=1,
                        tool_name=str(payload["tool"]),
                        status=str(payload.get("status") or "UNKNOWN"),
                        duration_ms=int(payload["durationMs"]),
                        sanitized_result={"status": payload.get("status")},
                    )
                )

    def finalize(self, state: AgentState) -> None:
        with self.factory.begin() as db:
            run = db.get(AgentRun, self.run_id)
            if run is None:
                raise RuntimeError("Agent run disappeared before finalization")
            progress = (
                self._cancelled_progress(db) if state["terminal_status"] == "CANCELLED" else None
            )
            run.status = state["terminal_status"] or "FAILED"
            run.model_calls = progress["modelCalls"] if progress else state["model_calls"]
            run.tool_calls = progress["toolCalls"] if progress else state["tool_calls"]
            run.usage = {
                "reportedTokens": (
                    progress["reportedTokens"]
                    if progress
                    else state["reported_tokens"]
                    if state["reported_usage_complete"]
                    else None
                ),
                "knownReportedTokens": (
                    progress["knownReportedTokens"] if progress else state["reported_tokens"]
                ),
                "reportedUsageComplete": (
                    progress["reportedUsageComplete"]
                    if progress
                    else state["reported_usage_complete"]
                ),
                "providerAttempts": (
                    progress["providerAttempts"] if progress else state["provider_attempts"]
                ),
                "providerRetries": (
                    progress["providerRetries"] if progress else state["provider_retries"]
                ),
                "modelLatencyMs": (
                    progress["modelLatencyMs"] if progress else state["model_latency_ms"]
                ),
                "toolLatencyMs": (
                    progress["toolLatencyMs"] if progress else state["tool_latency_ms"]
                ),
                "terminalReason": state["terminal_reason"],
            }
            run.completed_at = datetime.now(UTC)
            output = state["output"]
            if output is None:
                return
            for item in output.findings:
                policy_ref = next(
                    (ref for ref in item.evidence_refs if ref.record_type == "policy"), None
                )
                db.add(
                    Finding(
                        id=uuid4(),
                        session_id=self.session_id,
                        run_id=self.run_id,
                        policy_id=policy_ref.record_id if policy_ref else None,
                        category=item.category,
                        severity=item.severity,
                        summary=item.summary,
                        amount=item.financial_exposure,
                        evidence_refs=[ref.model_dump(mode="json") for ref in item.evidence_refs],
                    )
                )
            if output.recommended_action not in {
                ActionCategory.NO_ACTION,
                ActionCategory.REQUEST_RECEIPT_EVIDENCE,
            }:
                payload = {
                    "summary": output.summary,
                    "financialExposure": (
                        str(output.financial_exposure)
                        if isinstance(output.financial_exposure, Decimal)
                        else None
                    ),
                    "currency": output.currency,
                    "evidenceRefs": [
                        ref.model_dump(mode="json")
                        for finding in output.findings
                        for ref in finding.evidence_refs
                    ],
                    "policyRefs": [ref.model_dump(mode="json") for ref in output.policy_references],
                }
                db.add(
                    ActionProposal(
                        id=uuid4(),
                        session_id=self.session_id,
                        run_id=self.run_id,
                        case_id=self.case_id,
                        bound_evidence_version=run.base_evidence_version,
                        action_type=output.recommended_action,
                        payload=payload,
                        action_digest=proposal_digest(payload),
                        state="PENDING_APPROVAL",
                        expires_at=datetime.now(UTC) + timedelta(hours=1),
                    )
                )
                run.status = "AWAITING_APPROVAL"
            else:
                run.status = "COMPLETED"

    def _cancelled_progress(self, db: Session) -> dict[str, int | bool | None]:
        """Recover only factual, already-persisted progress after task cancellation.

        Async cancellation can interrupt LangGraph before its accumulated state is returned. The
        ordered event stream is already durable at that point, so it is the authoritative source
        for completed usage and observed call boundaries. An in-flight model call makes provider
        usage incomplete; it is never represented as zero.
        """

        events = db.scalars(
            select(RunEvent)
            .where(RunEvent.run_id == self.run_id, RunEvent.session_id == self.session_id)
            .order_by(RunEvent.sequence)
        ).all()
        model_started: set[int] = set()
        model_finished: set[int] = set()
        model_calls = 0
        tool_calls = 0
        known_tokens = 0
        provider_attempts = 0
        provider_retries = 0
        model_latency = 0
        tool_latency = 0
        usage_complete = True

        for event in events:
            payload = event.payload
            call = payload.get("call")
            call_number = call if isinstance(call, int) else 0
            if event.event_type.startswith("model.call.") and call_number:
                model_calls = max(model_calls, call_number)
            if event.event_type == "model.call.started" and call_number:
                model_started.add(call_number)
            elif event.event_type == "model.call.completed" and call_number:
                model_finished.add(call_number)
                usage = payload.get("usage")
                total = usage.get("totalTokens") if isinstance(usage, dict) else None
                if isinstance(total, int):
                    known_tokens += total
                else:
                    usage_complete = False
                usage_complete = usage_complete and payload.get("usageComplete") is True
                provider_attempts += int(payload.get("providerAttempts") or 0)
                provider_retries += int(payload.get("providerRetries") or 0)
                model_latency += int(payload.get("latencyMs") or 0)
            elif event.event_type == "model.call.failed" and call_number:
                model_finished.add(call_number)
                usage_complete = False
                provider_attempts += int(payload.get("attempt") or 0)
                provider_retries += max(int(payload.get("attempt") or 1) - 1, 0)
                model_latency += int(payload.get("latencyMs") or 0)

            if (
                event.event_type
                in {
                    "tool.call.requested",
                    "mcp.call.completed",
                    "mcp.call.failed",
                }
                and call_number
            ):
                tool_calls = max(tool_calls, call_number)
            if event.event_type in {"mcp.call.completed", "mcp.call.failed"}:
                tool_latency += int(payload.get("durationMs") or 0)

        usage_complete = usage_complete and model_started.issubset(model_finished)
        return {
            "modelCalls": model_calls,
            "toolCalls": tool_calls,
            "reportedTokens": known_tokens if usage_complete else None,
            "knownReportedTokens": known_tokens,
            "reportedUsageComplete": usage_complete,
            "providerAttempts": provider_attempts,
            "providerRetries": provider_retries,
            "modelLatencyMs": model_latency,
            "toolLatencyMs": tool_latency,
        }
