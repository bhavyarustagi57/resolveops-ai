import json
from decimal import Decimal

import pytest
from app.agent.contracts import (
    ActionCategory,
    EvidenceBackedFinding,
    InvestigationOutput,
    InvestigationStatus,
    Severity,
)
from app.agent.mcp_client import ScopedMCPClient
from app.agent.persistence import DatabaseEventSink
from app.agent.provider import (
    ModelTurn,
    ModelUsage,
    ProviderRequestError,
    ToolCallRequest,
    ToolResponse,
)
from app.agent.runtime import (
    InvestigationAgent,
    derive_material_finding_requirements,
    derive_typed_financial_claims,
)
from app.config import get_settings
from app.models import ActionProposal, AgentRun, InvestigationCase, RunEvent, ToolExecution
from app.seed import create_demo_session
from app.tools.context import ToolContext
from app.tools.schemas import EvidenceReference
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

pytestmark = pytest.mark.integration


class ControlledProvider:
    model_id = "controlled-test-provider"

    def __init__(self) -> None:
        self.turn = 0
        self.responses: list[ToolResponse] = []

    def start(self, prompt: str, catalog: list[dict]) -> None:
        assert "expected outcome" not in prompt.lower()
        assert len(catalog) == 11

    async def generate(
        self,
        tool_responses: list[ToolResponse],
        *,
        force_final: bool = False,
        correction: str | None = None,
        **_kwargs,
    ) -> ModelTurn:
        self.turn += 1
        if self.turn == 1:
            return ModelTurn(
                tool_calls=[
                    ToolCallRequest("call-1", "call-1", "get_invoice_context", {}),
                    ToolCallRequest("call-2", "call-2", "reconcile_invoice", {}),
                ],
                usage=ModelUsage(100, 20, 120),
                latency_ms=2,
            )

        if tool_responses:
            self.responses = tool_responses
        if not force_final:
            return ModelTurn(final_text="evidence gathering complete", usage=ModelUsage(0, 0, 0))
        reconciliation = next(
            response.result["data"]
            for response in self.responses
            if response.call.name == "reconcile_invoice"
        )
        reconciliation_references = [
            EvidenceReference.model_validate(item)
            for response in self.responses
            if response.call.name == "reconcile_invoice"
            for item in response.result["evidence_refs"]
        ]
        output = InvestigationOutput(
            status=InvestigationStatus.COMPLETED,
            summary="The invoice exceeds supported receipt evidence.",
            discrepancy_categories=["QUANTITY_VARIANCE"],
            findings=[
                EvidenceBackedFinding(
                    category="QUANTITY_VARIANCE",
                    severity=Severity.HIGH,
                    summary="Received quantity is below invoiced quantity.",
                    evidence_refs=reconciliation_references[:20],
                    financial_exposure=Decimal(reconciliation["potential_exposure"]),
                    currency=reconciliation["currency"],
                )
            ],
            financial_exposure=Decimal(reconciliation["potential_exposure"]),
            currency=reconciliation["currency"],
            missing_information=[],
            policy_references=[],
            recommended_action=ActionCategory.HOLD_INVOICE,
            human_approval_required=True,
            limitations=[],
        )
        return ModelTurn(
            final_text=json.dumps(output.model_dump(mode="json")),
            usage=ModelUsage(200, 100, 300),
            latency_ms=3,
            constrained=True,
        )

    async def close(self) -> None:
        return None


class ScenarioProvider:
    model_id = "controlled-scenario-provider"

    def __init__(self, sequence: list[tuple[str, dict]]) -> None:
        self.sequence = sequence
        self.turn = 0
        self.responses: list[ToolResponse] = []

    def start(self, prompt: str, catalog: list[dict]) -> None:
        assert all(name in {item["name"] for item in catalog} for name, _ in self.sequence)

    async def generate(
        self,
        tool_responses: list[ToolResponse],
        *,
        force_final: bool = False,
        correction: str | None = None,
        **_kwargs,
    ) -> ModelTurn:
        self.turn += 1
        if self.turn == 1:
            return ModelTurn(
                tool_calls=[
                    ToolCallRequest(f"call-{index}", f"call-{index}", name, arguments)
                    for index, (name, arguments) in enumerate(self.sequence, start=1)
                ]
            )
        if tool_responses:
            self.responses = tool_responses
        if not force_final:
            return ModelTurn(final_text="evidence gathering complete", usage=ModelUsage(0, 0, 0))
        refs = [
            EvidenceReference.model_validate(item)
            for response in self.responses
            for item in response.result["evidence_refs"]
        ]
        history = [
            {"tool": response.call.name, "result": response.result} for response in self.responses
        ]
        requirements = derive_material_finding_requirements(history)
        claims = derive_typed_financial_claims(history)
        claims_by_kind = {claim.kind: claim for claim in claims}
        canonical_categories = {
            "QUANTITY_DISCREPANCY": "QUANTITY_DISCREPANCY",
            "PRICE_DISCREPANCY": "PRICE_DISCREPANCY",
            "MISSING_RECEIPT": "MISSING_GOODS_RECEIPT",
            "INSUFFICIENT_RECONCILIATION_EVIDENCE": ("INSUFFICIENT_RECONCILIATION_EVIDENCE"),
            "STRONG_DUPLICATE_PAYMENT": "DUPLICATE_PAYMENT",
            "SUPPLIER_BANK_MISMATCH": "SUPPLIER_BANK_MISMATCH",
        }
        findings = [
            EvidenceBackedFinding(
                category=canonical_categories[requirement.kind],
                severity=Severity.MEDIUM,
                summary=f"Deterministic evidence supports {requirement.kind.lower()}.",
                evidence_refs=list(requirement.evidence_refs)[:20],
                financial_exposure=(
                    claims_by_kind[requirement.kind].amount
                    if requirement.kind in claims_by_kind
                    else None
                ),
                currency=(
                    claims_by_kind[requirement.kind].currency
                    if requirement.kind in claims_by_kind
                    else None
                ),
            )
            for requirement in requirements
        ]
        if not findings:
            findings = [
                EvidenceBackedFinding(
                    category="EVIDENCE_REVIEW",
                    severity=Severity.MEDIUM,
                    summary="The finding is supported by retrieved records.",
                    evidence_refs=refs[:1],
                    financial_exposure=None,
                    currency=None,
                )
            ]
        incomplete = any(
            requirement.requires_missing_information_or_limitation for requirement in requirements
        )
        overall = claims_by_kind.get("RECONCILIATION_TOTAL")
        if overall is None:
            finding_claims = [claim for claim in claims if claim.kind != "RECONCILIATION_TOTAL"]
            overall = finding_claims[0] if len(finding_claims) == 1 else None
        output = InvestigationOutput(
            status=(
                InvestigationStatus.INSUFFICIENT_EVIDENCE
                if incomplete
                else InvestigationStatus.COMPLETED
            ),
            summary="Controlled scenario evaluation completed.",
            discrepancy_categories=[finding.category for finding in findings],
            findings=findings,
            financial_exposure=overall.amount if overall is not None else None,
            currency=overall.currency if overall is not None else None,
            missing_information=["Additional reconciliation evidence is required"]
            if incomplete
            else [],
            policy_references=[],
            recommended_action=ActionCategory.NO_ACTION,
            human_approval_required=False,
            limitations=["Exposure remains unknown until evidence is complete"]
            if incomplete
            else [],
        )
        return ModelTurn(final_text=json.dumps(output.model_dump(mode="json")), constrained=True)

    async def close(self) -> None:
        return None


class FailingProvider:
    model_id = "controlled-failing-provider"

    def start(self, prompt: str, catalog: list[dict]) -> None:
        return None

    async def generate(self, tool_responses: list[ToolResponse], **kwargs) -> ModelTurn:
        raise ProviderRequestError(
            logical_request_id=kwargs["logical_request_id"],
            attempt_number=3,
            latency_ms=7,
            http_status=503,
            category="TRANSIENT_SERVER_ERROR",
            retryable=True,
        )

    async def close(self) -> None:
        return None


class EmptyMCP:
    def catalog(self) -> list[dict]:
        return []


def _seed_context(db_session: Session) -> ToolContext:
    demo_session, _ = create_demo_session(db_session)
    db_session.commit()
    case = db_session.scalar(
        select(InvestigationCase).where(
            InvestigationCase.session_id == demo_session.id,
            InvestigationCase.label == "RO-01",
        )
    )
    assert case is not None
    return ToolContext(session_id=demo_session.id, case_id=case.id)


@pytest.mark.anyio
async def test_langgraph_agent_routes_multiple_model_calls_through_real_mcp(
    db_session: Session,
) -> None:
    context = _seed_context(db_session)
    configured = get_settings().mcp_readonly_database_url
    assert configured is not None
    test_url = configured.rsplit("/", 1)[0] + "/resolveops_test"

    async with ScopedMCPClient(context, test_url) as mcp_client:
        case = db_session.get(InvestigationCase, context.case_id)
        run_id = __import__("uuid").uuid4()
        factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)
        sink = DatabaseEventSink(
            factory,
            run_id=run_id,
            session_id=context.session_id,
            case_id=context.case_id,
            evidence_version=case.evidence_version,
            model_id=ControlledProvider.model_id,
        )
        agent = InvestigationAgent(ControlledProvider(), mcp_client, events=sink, run_id=run_id)
        result = await agent.run(context, "Investigate the authorized procurement exception.")
        sink.finalize(result)

    assert result["terminal_status"] == "SUCCEEDED"
    assert result["model_calls"] == 3
    assert result["tool_calls"] == 2
    assert [item["tool"] for item in result["tool_history"]] == [
        "get_invoice_context",
        "reconcile_invoice",
    ]
    assert result["output"].financial_exposure == Decimal("500000.00")
    assert result["reported_tokens"] == 420
    db_session.expire_all()
    persisted = db_session.get(AgentRun, run_id)
    assert persisted.status == "AWAITING_APPROVAL"
    assert db_session.query(RunEvent).filter_by(run_id=run_id).count() >= 8
    assert db_session.query(ToolExecution).filter_by(run_id=run_id).count() == 2
    assert (
        db_session.query(ActionProposal).filter_by(run_id=run_id).one().state == "PENDING_APPROVAL"
    )


@pytest.mark.anyio
async def test_all_eight_scenarios_support_distinct_bounded_agent_paths(
    db_session: Session,
) -> None:
    sequences = {
        "RO-01": [("get_invoice_context", {}), ("reconcile_invoice", {})],
        "RO-02": [("check_duplicate_payment", {}), ("get_payment_history", {})],
        "RO-03": [("get_purchase_order", {}), ("reconcile_invoice", {})],
        "RO-04": [("get_goods_receipts", {}), ("reconcile_invoice", {})],
        "RO-05": [("get_supplier", {}), ("compare_supplier_bank", {})],
        "RO-06": [("get_invoice_context", {}), ("reconcile_invoice", {})],
        "RO-07": [("get_goods_receipts", {}), ("reconcile_invoice", {})],
        "RO-08": [
            ("get_supplier", {}),
            ("search_procurement_policies", {"query": "approval action"}),
        ],
    }
    configured = get_settings().mcp_readonly_database_url
    assert configured is not None
    test_url = configured.rsplit("/", 1)[0] + "/resolveops_test"

    observed = {}
    for label, sequence in sequences.items():
        demo_session, _ = create_demo_session(db_session)
        db_session.commit()
        case = db_session.scalar(
            select(InvestigationCase).where(
                InvestigationCase.session_id == demo_session.id,
                InvestigationCase.label == label,
            )
        )
        context = ToolContext(session_id=demo_session.id, case_id=case.id)
        async with ScopedMCPClient(context, test_url) as mcp_client:
            result = await InvestigationAgent(ScenarioProvider(sequence), mcp_client).run(
                context, "Investigate the authorized procurement exception."
            )
        assert result["terminal_status"] == "SUCCEEDED"
        observed[label] = [item["tool"] for item in result["tool_history"]]

    assert observed == {
        label: [name for name, _ in sequence] for label, sequence in sequences.items()
    }
    assert len({tuple(path) for path in observed.values()}) >= 6


@pytest.mark.anyio
async def test_provider_failure_persists_sanitized_diagnostics_and_no_business_mutation(
    db_session: Session,
) -> None:
    context = _seed_context(db_session)
    case = db_session.get(InvestigationCase, context.case_id)
    run_id = __import__("uuid").uuid4()
    factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)
    sink = DatabaseEventSink(
        factory,
        run_id=run_id,
        session_id=context.session_id,
        case_id=context.case_id,
        evidence_version=case.evidence_version,
        model_id=FailingProvider.model_id,
    )

    agent = InvestigationAgent(FailingProvider(), EmptyMCP(), events=sink, run_id=run_id)
    result = await agent.run(context, "Investigate the authorized procurement exception.")
    sink.finalize(result)

    db_session.expire_all()
    persisted = db_session.get(AgentRun, run_id)
    failed = db_session.scalar(
        select(RunEvent).where(
            RunEvent.run_id == run_id,
            RunEvent.event_type == "model.call.failed",
        )
    )
    assert persisted.status == "FAILED"
    assert persisted.usage["reportedTokens"] is None
    assert persisted.usage["knownReportedTokens"] == 0
    assert persisted.usage["providerAttempts"] == 3
    assert failed.payload == {
        "call": 1,
        "logicalRequestId": f"{run_id}:1",
        "attempt": 3,
        "latencyMs": 7,
        "httpStatus": 503,
        "errorCategory": "TRANSIENT_SERVER_ERROR",
        "retryable": True,
        "finalOutcome": "FAILED",
        "message": "The model service could not complete the request.",
    }
    assert db_session.query(ToolExecution).filter_by(run_id=run_id).count() == 0
    assert db_session.query(ActionProposal).filter_by(run_id=run_id).count() == 0


def test_cancelled_run_recovers_completed_metrics_from_persisted_events(
    db_session: Session,
) -> None:
    context = _seed_context(db_session)
    case = db_session.get(InvestigationCase, context.case_id)
    run_id = __import__("uuid").uuid4()
    factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)
    sink = DatabaseEventSink(
        factory,
        run_id=run_id,
        session_id=context.session_id,
        case_id=context.case_id,
        evidence_version=case.evidence_version,
        model_id="controlled",
    )
    sink.emit("model.call.started", {"call": 1})
    sink.emit(
        "model.call.completed",
        {
            "call": 1,
            "latencyMs": 125,
            "usage": {"totalTokens": 240},
            "providerAttempts": 1,
            "providerRetries": 0,
            "usageComplete": True,
        },
    )
    sink.emit("tool.call.requested", {"call": 1, "tool": "get_invoice_context"})
    sink.emit(
        "mcp.call.completed",
        {"call": 1, "tool": "get_invoice_context", "status": "OK", "durationMs": 18},
    )
    sink.emit("model.call.started", {"call": 2})

    cancelled_state = {
        "terminal_status": "CANCELLED",
        "terminal_reason": "CANCELLED_BY_USER",
        "model_calls": 0,
        "tool_calls": 0,
        "reported_tokens": 0,
        "reported_usage_complete": True,
        "provider_attempts": 0,
        "provider_retries": 0,
        "model_latency_ms": 0,
        "tool_latency_ms": 0,
        "output": None,
    }
    sink.finalize(cancelled_state)  # type: ignore[arg-type]

    db_session.expire_all()
    persisted = db_session.get(AgentRun, run_id)
    assert persisted is not None
    assert persisted.model_calls == 2
    assert persisted.tool_calls == 1
    assert persisted.usage == {
        "reportedTokens": None,
        "knownReportedTokens": 240,
        "reportedUsageComplete": False,
        "providerAttempts": 1,
        "providerRetries": 0,
        "modelLatencyMs": 125,
        "toolLatencyMs": 18,
        "terminalReason": "CANCELLED_BY_USER",
    }
