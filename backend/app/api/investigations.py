import asyncio
from collections.abc import AsyncIterable
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Header, Query, Request, status
from fastapi.sse import EventSourceResponse, ServerSentEvent
from sqlalchemy import func, select

from app.admission import enforce_investigation_admission
from app.agent.persistence import apply_reconstructed_progress, reconstruct_run_progress
from app.api.dependencies import CurrentSession, DbSession
from app.config import get_settings
from app.db import SessionFactory
from app.errors import AppError
from app.models import (
    ActionProposal,
    AgentRun,
    AuditEvent,
    Finding,
    InvestigationCase,
    RunEvent,
)
from app.schemas import (
    ApprovalResponse,
    AuditEventResponse,
    AuditListResponse,
    ExecutionResponse,
    FindingResponse,
    InvestigationListResponse,
    InvestigationResponse,
    ProposalDecisionRequest,
    ProposalResponse,
    RunEventResponse,
    StartInvestigationRequest,
)
from app.services.actions import ProposalConflict, decide_proposal, execute_approved_proposal

router = APIRouter()
settings = get_settings()
ACTIVE_RUN_STATES = {"QUEUED", "RUNNING", "CANCEL_REQUESTED"}
TERMINAL_RUN_STATES = {
    "AWAITING_APPROVAL",
    "COMPLETED",
    "CANCELLED",
    "FAILED",
    "LIMITED",
    "INTERRUPTED",
    "APPROVED",
    "REJECTED",
}


def _mutation_guard(request: Request, csrf: str | None) -> None:
    if csrf != "1":
        raise AppError("CSRF_REQUIRED", "A valid CSRF request header is required", 403)
    origin = request.headers.get("origin")
    if origin and origin not in settings.allowed_origins:
        raise AppError("ORIGIN_REJECTED", "Request origin is not allowed", 403)


def _run_or_404(db: DbSession, session_id: UUID, run_id: UUID) -> AgentRun:
    run = db.scalar(
        select(AgentRun).where(AgentRun.id == run_id, AgentRun.session_id == session_id)
    )
    if run is None:
        raise AppError("INVESTIGATION_NOT_FOUND", "Investigation was not found", 404)
    return run


def _serialize_run(db: DbSession, run: AgentRun) -> InvestigationResponse:
    findings = db.scalars(
        select(Finding).where(Finding.run_id == run.id, Finding.session_id == run.session_id)
    ).all()
    proposal = db.scalar(
        select(ActionProposal).where(
            ActionProposal.run_id == run.id,
            ActionProposal.session_id == run.session_id,
        )
    )
    return InvestigationResponse(
        id=run.id,
        case_id=run.case_id,
        status=run.status,
        model_id=run.model_id,
        model_calls=run.model_calls,
        tool_calls=run.tool_calls,
        usage=run.usage,
        cancellation_requested=run.cancellation_requested,
        started_at=run.started_at,
        completed_at=run.completed_at,
        findings=[FindingResponse.model_validate(item) for item in findings],
        proposal=ProposalResponse.model_validate(proposal) if proposal else None,
    )


@router.post(
    "/cases/{case_id}/investigations",
    response_model=InvestigationResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def start_investigation(
    case_id: UUID,
    body: StartInvestigationRequest,
    request: Request,
    db: DbSession,
    current: CurrentSession,
    csrf: Annotated[str | None, Header(alias="X-ResolveOps-CSRF")] = None,
) -> InvestigationResponse:
    _mutation_guard(request, csrf)
    case = db.scalar(
        select(InvestigationCase)
        .where(InvestigationCase.id == case_id, InvestigationCase.session_id == current.id)
        .with_for_update()
    )
    if case is None:
        raise AppError("CASE_NOT_FOUND", "Case was not found", 404)
    active = db.scalar(
        select(AgentRun).where(
            AgentRun.session_id == current.id,
            AgentRun.case_id == case_id,
            AgentRun.status.in_(ACTIVE_RUN_STATES),
        )
    )
    if active is not None:
        raise AppError("ACTIVE_INVESTIGATION_EXISTS", "This case already has an active run", 409)
    enforce_investigation_admission(
        db,
        session_id=current.id,
        max_active=settings.max_active_investigations,
        session_limit=settings.session_investigation_limit,
        window_seconds=settings.investigation_window_seconds,
    )

    run = AgentRun(
        id=uuid4(),
        session_id=current.id,
        case_id=case.id,
        base_evidence_version=case.evidence_version,
        status="QUEUED",
        model_id=settings.llm_model.strip() or None,
        model_calls=0,
        tool_calls=0,
        usage=None,
    )
    db.add(run)
    db.flush()
    db.add(
        RunEvent(
            session_id=current.id,
            run_id=run.id,
            sequence=1,
            event_type="run.queued",
            payload={"caseId": str(case.id)},
        )
    )
    db.commit()
    request.app.state.investigation_manager.start(
        run_id=run.id,
        session_id=current.id,
        case_id=case.id,
        evidence_version=case.evidence_version,
        objective=body.objective,
    )
    return _serialize_run(db, run)


@router.get("/cases/{case_id}/investigations", response_model=InvestigationListResponse)
def case_investigations(
    case_id: UUID, db: DbSession, current: CurrentSession
) -> InvestigationListResponse:
    case = db.scalar(
        select(InvestigationCase.id).where(
            InvestigationCase.id == case_id, InvestigationCase.session_id == current.id
        )
    )
    if case is None:
        raise AppError("CASE_NOT_FOUND", "Case was not found", 404)
    runs = db.scalars(
        select(AgentRun)
        .where(AgentRun.case_id == case_id, AgentRun.session_id == current.id)
        .order_by(AgentRun.started_at.desc())
    ).all()
    return InvestigationListResponse(data=[_serialize_run(db, run) for run in runs])


@router.get("/investigations/{run_id}", response_model=InvestigationResponse)
def investigation(run_id: UUID, db: DbSession, current: CurrentSession) -> InvestigationResponse:
    return _serialize_run(db, _run_or_404(db, current.id, run_id))


@router.get("/investigations/{run_id}/events", response_class=EventSourceResponse)
async def investigation_events(
    run_id: UUID,
    request: Request,
    db: DbSession,
    current: CurrentSession,
    after: Annotated[int, Query(ge=0)] = 0,
    last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
) -> AsyncIterable[ServerSentEvent]:
    _run_or_404(db, current.id, run_id)
    if last_event_id:
        try:
            after = max(after, int(last_event_id))
        except ValueError as exc:
            raise AppError("INVALID_EVENT_ID", "Last-Event-ID must be an integer", 400) from exc

    sequence = after
    idle_ticks = 0
    opened_at = asyncio.get_running_loop().time()
    while True:
        if asyncio.get_running_loop().time() - opened_at >= settings.sse_max_connection_seconds:
            return
        if await request.is_disconnected():
            return
        with SessionFactory() as event_db:
            events = event_db.scalars(
                select(RunEvent)
                .where(
                    RunEvent.run_id == run_id,
                    RunEvent.session_id == current.id,
                    RunEvent.sequence > sequence,
                )
                .order_by(RunEvent.sequence)
                .limit(100)
            ).all()
            run_status = event_db.scalar(
                select(AgentRun.status).where(
                    AgentRun.id == run_id, AgentRun.session_id == current.id
                )
            )
        for event in events:
            sequence = event.sequence
            yield ServerSentEvent(
                data=RunEventResponse.model_validate(event).model_dump(mode="json", by_alias=True),
                event=event.event_type,
                id=str(event.sequence),
                retry=1500,
            )
        if run_status in TERMINAL_RUN_STATES and not events:
            return
        idle_ticks += 1
        if idle_ticks >= 60:
            yield ServerSentEvent(comment="keepalive")
            idle_ticks = 0
        await asyncio.sleep(0.25)


@router.post("/investigations/{run_id}/cancellation", response_model=InvestigationResponse)
def cancel_investigation(
    run_id: UUID,
    request: Request,
    db: DbSession,
    current: CurrentSession,
    csrf: Annotated[str | None, Header(alias="X-ResolveOps-CSRF")] = None,
) -> InvestigationResponse:
    _mutation_guard(request, csrf)
    run = db.scalar(
        select(AgentRun)
        .where(AgentRun.id == run_id, AgentRun.session_id == current.id)
        .with_for_update()
    )
    if run is None:
        raise AppError("INVESTIGATION_NOT_FOUND", "Investigation was not found", 404)
    if run.status not in ACTIVE_RUN_STATES:
        raise AppError("INVESTIGATION_NOT_ACTIVE", "Investigation is not active", 409)
    run.cancellation_requested = True
    run.status = "CANCEL_REQUESTED"
    proposals = db.scalars(
        select(ActionProposal).where(
            ActionProposal.run_id == run.id,
            ActionProposal.session_id == current.id,
            ActionProposal.state == "PENDING_APPROVAL",
        )
    ).all()
    for proposal in proposals:
        proposal.state = "CANCELLED"
    sequence = (
        db.scalar(
            select(func.coalesce(func.max(RunEvent.sequence), 0)).where(RunEvent.run_id == run.id)
        )
        or 0
    )
    db.add(
        RunEvent(
            session_id=current.id,
            run_id=run.id,
            sequence=sequence + 1,
            event_type="run.cancellation_requested",
            payload={"requestedAt": datetime.now(UTC).isoformat()},
        )
    )
    db.commit()
    if not request.app.state.investigation_manager.cancel(run.id):
        run.status = "CANCELLED"
        run.completed_at = datetime.now(UTC)
        apply_reconstructed_progress(
            run,
            reconstruct_run_progress(db, run_id=run.id, session_id=current.id),
            terminal_reason="CANCELLED_BY_USER",
        )
        sequence += 1
        db.add(
            RunEvent(
                session_id=current.id,
                run_id=run.id,
                sequence=sequence + 1,
                event_type="run.cancelled",
                payload={"reason": "NO_ACTIVE_PROCESS"},
            )
        )
        db.commit()
    return _serialize_run(db, run)


@router.get("/investigations/{run_id}/findings", response_model=list[FindingResponse])
def investigation_findings(
    run_id: UUID, db: DbSession, current: CurrentSession
) -> list[FindingResponse]:
    _run_or_404(db, current.id, run_id)
    return [
        FindingResponse.model_validate(item)
        for item in db.scalars(
            select(Finding).where(Finding.run_id == run_id, Finding.session_id == current.id)
        ).all()
    ]


@router.get("/investigations/{run_id}/proposal", response_model=ProposalResponse | None)
def investigation_proposal(
    run_id: UUID, db: DbSession, current: CurrentSession
) -> ProposalResponse | None:
    _run_or_404(db, current.id, run_id)
    proposal = db.scalar(
        select(ActionProposal).where(
            ActionProposal.run_id == run_id, ActionProposal.session_id == current.id
        )
    )
    return ProposalResponse.model_validate(proposal) if proposal else None


@router.post("/proposals/{proposal_id}/decisions", response_model=ApprovalResponse)
def proposal_decision(
    proposal_id: UUID,
    body: ProposalDecisionRequest,
    request: Request,
    db: DbSession,
    current: CurrentSession,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=80)],
    csrf: Annotated[str | None, Header(alias="X-ResolveOps-CSRF")] = None,
) -> ApprovalResponse:
    _mutation_guard(request, csrf)
    try:
        approval = decide_proposal(
            db,
            session_id=current.id,
            proposal_id=proposal_id,
            decision=body.decision,
            supplied_digest=body.action_digest,
            idempotency_key=idempotency_key,
        )
        db.commit()
        db.refresh(approval)
    except ProposalConflict as exc:
        db.rollback()
        raise AppError("PROPOSAL_CONFLICT", str(exc), 409) from exc
    return ApprovalResponse.model_validate(approval)


@router.post("/proposals/{proposal_id}/execution", response_model=ExecutionResponse)
def execute_proposal(
    proposal_id: UUID,
    request: Request,
    db: DbSession,
    current: CurrentSession,
    csrf: Annotated[str | None, Header(alias="X-ResolveOps-CSRF")] = None,
) -> ExecutionResponse:
    _mutation_guard(request, csrf)
    try:
        result = execute_approved_proposal(db, session_id=current.id, proposal_id=proposal_id)
        db.commit()
        proposal = db.scalar(
            select(ActionProposal).where(
                ActionProposal.id == proposal_id, ActionProposal.session_id == current.id
            )
        )
        assert proposal is not None
    except ProposalConflict as exc:
        db.rollback()
        raise AppError("PROPOSAL_CONFLICT", str(exc), 409) from exc
    return ExecutionResponse(proposal_id=proposal.id, state=proposal.state, result=result)


@router.get("/cases/{case_id}/audit-events", response_model=AuditListResponse)
def case_audit_events(case_id: UUID, db: DbSession, current: CurrentSession) -> AuditListResponse:
    case = db.scalar(
        select(InvestigationCase.id).where(
            InvestigationCase.id == case_id, InvestigationCase.session_id == current.id
        )
    )
    if case is None:
        raise AppError("CASE_NOT_FOUND", "Case was not found", 404)
    events = db.scalars(
        select(AuditEvent)
        .where(AuditEvent.case_id == case_id, AuditEvent.session_id == current.id)
        .order_by(AuditEvent.occurred_at.desc())
        .limit(200)
    ).all()
    return AuditListResponse(data=[AuditEventResponse.model_validate(event) for event in events])
