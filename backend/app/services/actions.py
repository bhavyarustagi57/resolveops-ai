import hashlib
import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    ActionProposal,
    AgentRun,
    Approval,
    AuditEvent,
    InvestigationCase,
    Invoice,
)


class ProposalConflict(ValueError):
    """A proposal is not eligible for the requested transition."""


def proposal_digest(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _locked_proposal(db: Session, session_id: UUID, proposal_id: UUID) -> ActionProposal:
    proposal = db.scalar(
        select(ActionProposal)
        .where(
            ActionProposal.id == proposal_id,
            ActionProposal.session_id == session_id,
        )
        .with_for_update()
    )
    if proposal is None:
        raise ProposalConflict("proposal was not found")
    return proposal


def _validate_current(db: Session, proposal: ActionProposal) -> tuple[InvestigationCase, AgentRun]:
    case = db.scalar(
        select(InvestigationCase)
        .where(
            InvestigationCase.id == proposal.case_id,
            InvestigationCase.session_id == proposal.session_id,
        )
        .with_for_update()
    )
    run = db.scalar(
        select(AgentRun).where(
            AgentRun.id == proposal.run_id,
            AgentRun.session_id == proposal.session_id,
        )
    )
    if case is None or run is None:
        raise ProposalConflict("proposal authorization context is unavailable")
    if run.cancellation_requested or run.status == "CANCELLED":
        raise ProposalConflict("cancelled investigations cannot authorize actions")
    if proposal.expires_at <= datetime.now(UTC):
        raise ProposalConflict("proposal has expired")
    if proposal.bound_evidence_version != case.evidence_version:
        raise ProposalConflict("proposal is stale")
    if proposal.action_digest != proposal_digest(proposal.payload):
        raise ProposalConflict("proposal integrity validation failed")
    return case, run


def decide_proposal(
    db: Session,
    *,
    session_id: UUID,
    proposal_id: UUID,
    decision: str,
    supplied_digest: str,
    idempotency_key: str,
) -> Approval:
    if decision not in {"APPROVE", "REJECT"}:
        raise ProposalConflict("decision must be APPROVE or REJECT")
    proposal = _locked_proposal(db, session_id, proposal_id)
    existing = db.scalar(select(Approval).where(Approval.proposal_id == proposal.id))
    if existing is not None:
        if existing.idempotency_key == idempotency_key and existing.decision == decision:
            return existing
        raise ProposalConflict("proposal was already resolved")
    if proposal.state != "PENDING_APPROVAL":
        raise ProposalConflict("proposal is not pending approval")
    if supplied_digest != proposal.action_digest:
        raise ProposalConflict("proposal digest does not match")
    _case, run = _validate_current(db, proposal)

    approval = Approval(
        id=uuid4(),
        session_id=session_id,
        proposal_id=proposal.id,
        idempotency_key=idempotency_key,
        decision=decision,
    )
    proposal.state = "APPROVED" if decision == "APPROVE" else "REJECTED"
    run.status = "APPROVED" if decision == "APPROVE" else "REJECTED"
    db.add(approval)
    db.add(
        AuditEvent(
            id=uuid4(),
            session_id=session_id,
            case_id=proposal.case_id,
            run_id=proposal.run_id,
            proposal_id=proposal.id,
            actor_type="HUMAN",
            event_type="PROPOSAL_APPROVED" if decision == "APPROVE" else "PROPOSAL_REJECTED",
            details={"decision": decision, "actionType": proposal.action_type},
        )
    )
    return approval


def execute_approved_proposal(
    db: Session, *, session_id: UUID, proposal_id: UUID
) -> dict[str, object]:
    proposal = _locked_proposal(db, session_id, proposal_id)
    if proposal.state == "EXECUTED":
        event = db.scalar(
            select(AuditEvent).where(
                AuditEvent.session_id == session_id,
                AuditEvent.proposal_id == proposal.id,
                AuditEvent.event_type == "ACTION_EXECUTED",
            )
        )
        if event is None:
            raise ProposalConflict("executed proposal is missing its audit record")
        return dict(event.details)
    if proposal.state != "APPROVED":
        raise ProposalConflict("proposal must be approved before execution")
    approval = db.scalar(
        select(Approval).where(
            Approval.session_id == session_id,
            Approval.proposal_id == proposal.id,
            Approval.decision == "APPROVE",
        )
    )
    if approval is None:
        raise ProposalConflict("proposal must be approved before execution")
    case, run = _validate_current(db, proposal)
    invoice = db.scalar(
        select(Invoice)
        .where(Invoice.id == case.invoice_id, Invoice.session_id == session_id)
        .with_for_update()
    )
    if invoice is None:
        raise ProposalConflict("authorized invoice was not found")

    before = {"caseStatus": case.status, "invoiceStatus": invoice.status}
    if proposal.action_type == "HOLD_INVOICE":
        invoice.status = "ON_HOLD"
        case.status = "ACTION_EXECUTED"
    elif proposal.action_type == "FLAG_DUPLICATE":
        invoice.status = "FLAGGED_DUPLICATE"
        case.status = "ACTION_EXECUTED"
    elif proposal.action_type == "CREATE_REVIEW_TASK":
        case.status = "REVIEW_REQUIRED"
    else:
        raise ProposalConflict("proposal action is not executable")

    after = {"caseStatus": case.status, "invoiceStatus": invoice.status}
    details: dict[str, object] = {
        "actionType": proposal.action_type,
        "before": before,
        "after": after,
    }
    proposal.state = "EXECUTED"
    run.status = "COMPLETED"
    db.add(
        AuditEvent(
            id=uuid4(),
            session_id=session_id,
            case_id=case.id,
            run_id=proposal.run_id,
            proposal_id=proposal.id,
            actor_type="SYSTEM",
            event_type="ACTION_EXECUTED",
            details=details,
        )
    )
    return details
