from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from app.models import (
    ActionProposal,
    AgentRun,
    Approval,
    AuditEvent,
    InvestigationCase,
    Invoice,
)
from app.seed import create_demo_session
from app.services.actions import decide_proposal, execute_approved_proposal
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

pytestmark = pytest.mark.integration


def _pending_hold(db: Session) -> tuple[object, InvestigationCase, ActionProposal]:
    demo_session, _ = create_demo_session(db)
    case = db.scalar(
        select(InvestigationCase).where(
            InvestigationCase.session_id == demo_session.id,
            InvestigationCase.label == "RO-01",
        )
    )
    assert case is not None
    run = AgentRun(
        id=uuid4(),
        session_id=demo_session.id,
        case_id=case.id,
        base_evidence_version=case.evidence_version,
        status="AWAITING_APPROVAL",
        model_id="controlled",
    )
    proposal = ActionProposal(
        id=uuid4(),
        session_id=demo_session.id,
        run_id=run.id,
        case_id=case.id,
        bound_evidence_version=case.evidence_version,
        action_type="HOLD_INVOICE",
        payload={
            "summary": "Quantity discrepancy",
            "financialExposure": "500000.00",
            "currency": "INR",
        },
        action_digest="",
        state="PENDING_APPROVAL",
        expires_at=datetime.now(UTC) + timedelta(hours=1),
    )
    db.add(run)
    db.flush()
    db.add(proposal)
    db.flush()
    return demo_session, case, proposal


def test_approved_proposal_executes_once_and_records_audit(db_session: Session) -> None:
    demo_session, case, proposal = _pending_hold(db_session)
    from app.services.actions import proposal_digest

    proposal.action_digest = proposal_digest(proposal.payload)
    approval = decide_proposal(
        db_session,
        session_id=demo_session.id,
        proposal_id=proposal.id,
        decision="APPROVE",
        supplied_digest=proposal.action_digest,
        idempotency_key="approve-ro01",
    )
    result = execute_approved_proposal(
        db_session, session_id=demo_session.id, proposal_id=proposal.id
    )
    repeated = execute_approved_proposal(
        db_session, session_id=demo_session.id, proposal_id=proposal.id
    )
    db_session.commit()

    invoice = db_session.get(Invoice, case.invoice_id)
    assert approval.decision == "APPROVE"
    assert result == repeated
    assert result["after"]["invoiceStatus"] == "ON_HOLD"
    assert invoice is not None and invoice.status == "ON_HOLD"
    assert proposal.state == "EXECUTED"
    assert (
        db_session.scalar(select(Approval).where(Approval.proposal_id == proposal.id)) is not None
    )
    assert (
        len(
            db_session.scalars(
                select(AuditEvent).where(
                    AuditEvent.session_id == demo_session.id,
                    AuditEvent.proposal_id == proposal.id,
                    AuditEvent.event_type == "ACTION_EXECUTED",
                )
            ).all()
        )
        == 1
    )


def test_rejection_and_modified_proposals_fail_closed(db_session: Session) -> None:
    demo_session, _case, proposal = _pending_hold(db_session)
    from app.services.actions import ProposalConflict, proposal_digest

    proposal.action_digest = proposal_digest(proposal.payload)
    decide_proposal(
        db_session,
        session_id=demo_session.id,
        proposal_id=proposal.id,
        decision="REJECT",
        supplied_digest=proposal.action_digest,
        idempotency_key="reject-ro01",
    )
    with pytest.raises(ProposalConflict, match="approved"):
        execute_approved_proposal(db_session, session_id=demo_session.id, proposal_id=proposal.id)

    _other_session, _other_case, modified = _pending_hold(db_session)
    modified.action_digest = proposal_digest(modified.payload)
    with pytest.raises(ProposalConflict, match="digest"):
        decide_proposal(
            db_session,
            session_id=modified.session_id,
            proposal_id=modified.id,
            decision="APPROVE",
            supplied_digest="0" * 64,
            idempotency_key="modified",
        )

    modified.payload = {**modified.payload, "currency": "USD"}
    with pytest.raises(ProposalConflict, match="integrity"):
        decide_proposal(
            db_session,
            session_id=modified.session_id,
            proposal_id=modified.id,
            decision="APPROVE",
            supplied_digest=modified.action_digest,
            idempotency_key="tampered",
        )


def test_stale_proposal_fails_closed(db_session: Session) -> None:
    demo_session, case, proposal = _pending_hold(db_session)
    from app.services.actions import ProposalConflict, proposal_digest

    proposal.action_digest = proposal_digest(proposal.payload)
    case.evidence_version += 1
    with pytest.raises(ProposalConflict, match="stale"):
        decide_proposal(
            db_session,
            session_id=demo_session.id,
            proposal_id=proposal.id,
            decision="APPROVE",
            supplied_digest=proposal.action_digest,
            idempotency_key="stale",
        )


def test_unsupported_action_rolls_back_without_business_mutation(db_session: Session) -> None:
    demo_session, case, proposal = _pending_hold(db_session)
    from app.services.actions import ProposalConflict, proposal_digest

    proposal.action_type = "UNSUPPORTED_ACTION"
    proposal.action_digest = proposal_digest(proposal.payload)
    decide_proposal(
        db_session,
        session_id=demo_session.id,
        proposal_id=proposal.id,
        decision="APPROVE",
        supplied_digest=proposal.action_digest,
        idempotency_key="approve-unsupported",
    )
    case_id = case.id
    invoice_id = case.invoice_id
    invoice = db_session.get(Invoice, case.invoice_id)
    assert invoice is not None
    original_invoice_status = invoice.status
    original_case_status = case.status
    db_session.commit()

    with pytest.raises(ProposalConflict, match="not executable"):
        execute_approved_proposal(
            db_session,
            session_id=demo_session.id,
            proposal_id=proposal.id,
        )
    db_session.rollback()
    db_session.expire_all()

    assert db_session.get(Invoice, invoice_id).status == original_invoice_status
    assert db_session.get(InvestigationCase, case_id).status == original_case_status


def test_concurrent_decisions_allow_exactly_one_winner(db_session: Session) -> None:
    demo_session, _case, proposal = _pending_hold(db_session)
    from app.services.actions import ProposalConflict, proposal_digest

    proposal.action_digest = proposal_digest(proposal.payload)
    session_id = demo_session.id
    proposal_id = proposal.id
    digest = proposal.action_digest
    db_session.commit()
    factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)

    def decide(key: str) -> str:
        try:
            with factory.begin() as concurrent_db:
                decide_proposal(
                    concurrent_db,
                    session_id=session_id,
                    proposal_id=proposal_id,
                    decision="APPROVE",
                    supplied_digest=digest,
                    idempotency_key=key,
                )
            return "APPROVED"
        except ProposalConflict:
            return "CONFLICT"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(decide, ["concurrent-a", "concurrent-b"]))

    assert sorted(outcomes) == ["APPROVED", "CONFLICT"]


def test_concurrent_execution_is_idempotent_and_records_one_audit(db_session: Session) -> None:
    demo_session, _case, proposal = _pending_hold(db_session)
    from app.services.actions import proposal_digest

    proposal.action_digest = proposal_digest(proposal.payload)
    decide_proposal(
        db_session,
        session_id=demo_session.id,
        proposal_id=proposal.id,
        decision="APPROVE",
        supplied_digest=proposal.action_digest,
        idempotency_key="approve-concurrent-execution",
    )
    session_id, proposal_id = demo_session.id, proposal.id
    db_session.commit()
    factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)

    def execute() -> dict[str, object]:
        with factory.begin() as concurrent_db:
            return execute_approved_proposal(
                concurrent_db, session_id=session_id, proposal_id=proposal_id
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _index: execute(), range(2)))

    assert results[0] == results[1]
    assert (
        len(
            db_session.scalars(
                select(AuditEvent).where(
                    AuditEvent.proposal_id == proposal_id,
                    AuditEvent.event_type == "ACTION_EXECUTED",
                )
            ).all()
        )
        == 1
    )
