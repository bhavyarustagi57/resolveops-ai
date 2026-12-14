from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from app.main import app
from app.models import ActionProposal, AgentRun, Finding, InvestigationCase, RunEvent
from app.services.actions import proposal_digest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

pytestmark = pytest.mark.integration
MUTATION_HEADERS = {"X-ResolveOps-CSRF": "1", "Origin": "http://localhost:5173"}


@pytest.fixture()
def client(db_session: Session) -> TestClient:
    with TestClient(app) as test_client:
        response = test_client.post("/api/v1/sessions")
        assert response.status_code == 201
        yield test_client


def _case(client: TestClient, label: str = "RO-01") -> dict:
    return client.get("/api/v1/cases", params={"search": label}).json()["data"][0]


def _pending_proposal(db: Session, client: TestClient) -> tuple[AgentRun, ActionProposal]:
    case_id = _case(client)["id"]
    case = db.get(InvestigationCase, case_id)
    assert case is not None
    run = AgentRun(
        id=uuid4(),
        session_id=case.session_id,
        case_id=case.id,
        base_evidence_version=case.evidence_version,
        status="AWAITING_APPROVAL",
        model_id="controlled-provider",
        model_calls=2,
        tool_calls=3,
        usage={"reportedTokens": 321, "modelLatencyMs": 42, "toolLatencyMs": 7},
        completed_at=datetime.now(UTC),
    )
    db.add(run)
    db.flush()
    payload = {
        "summary": "Quantity discrepancy",
        "financialExposure": "500000.00",
        "currency": "INR",
        "evidenceRefs": [],
        "policyRefs": [],
    }
    proposal = ActionProposal(
        id=uuid4(),
        session_id=case.session_id,
        run_id=run.id,
        case_id=case.id,
        bound_evidence_version=case.evidence_version,
        action_type="HOLD_INVOICE",
        payload=payload,
        action_digest=proposal_digest(payload),
        state="PENDING_APPROVAL",
        expires_at=datetime.now(UTC) + timedelta(hours=1),
    )
    db.add(proposal)
    db.add_all(
        [
            RunEvent(
                session_id=case.session_id,
                run_id=run.id,
                sequence=1,
                event_type="run.queued",
                payload={"caseId": str(case.id)},
            ),
            RunEvent(
                session_id=case.session_id,
                run_id=run.id,
                sequence=2,
                event_type="run.terminal",
                payload={"status": "SUCCEEDED"},
            ),
        ]
    )
    db.commit()
    return run, proposal


def test_authorized_start_persists_run_and_prevents_duplicate_active_attempt(
    client: TestClient,
) -> None:
    case = _case(client)

    class RecordingManager:
        def __init__(self) -> None:
            self.started: list[dict] = []

        def start(self, **kwargs: object) -> None:
            self.started.append(kwargs)

    manager = RecordingManager()
    app.state.investigation_manager = manager

    started = client.post(
        f"/api/v1/cases/{case['id']}/investigations",
        json={},
        headers=MUTATION_HEADERS,
    )
    duplicate = client.post(
        f"/api/v1/cases/{case['id']}/investigations",
        json={},
        headers=MUTATION_HEADERS,
    )

    assert started.status_code == 202
    assert started.json()["status"] == "QUEUED"
    assert len(manager.started) == 1
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "ACTIVE_INVESTIGATION_EXISTS"


def test_application_wide_active_investigation_limit_returns_429(
    client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.api import investigations

    first_case = db_session.get(InvestigationCase, _case(client, "RO-01")["id"])
    second_case = _case(client, "RO-02")
    assert first_case is not None
    db_session.add(
        AgentRun(
            session_id=first_case.session_id,
            case_id=first_case.id,
            base_evidence_version=first_case.evidence_version,
            status="RUNNING",
            model_id="controlled",
        )
    )
    db_session.commit()
    monkeypatch.setattr(investigations.settings, "max_active_investigations", 1)

    response = client.post(
        f"/api/v1/cases/{second_case['id']}/investigations",
        json={},
        headers=MUTATION_HEADERS,
    )

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "INVESTIGATION_CAPACITY_REACHED"


def test_history_detail_and_replayed_events_are_session_scoped(
    client: TestClient, db_session: Session
) -> None:
    run, proposal = _pending_proposal(db_session, client)

    history = client.get(f"/api/v1/cases/{run.case_id}/investigations")
    detail = client.get(f"/api/v1/investigations/{run.id}")
    with client.stream("GET", f"/api/v1/investigations/{run.id}/events?after=1") as stream:
        body = "".join(stream.iter_text())

    assert history.status_code == 200
    assert history.json()["data"][0]["proposal"]["id"] == str(proposal.id)
    assert detail.json()["usage"]["reportedTokens"] == 321
    assert "id: 2" in body
    assert "run.terminal" in body
    assert "run.queued" not in body

    foreign = TestClient(app)
    foreign.post("/api/v1/sessions")
    assert foreign.get(f"/api/v1/investigations/{run.id}").status_code == 404
    foreign.close()


def test_historical_evidence_references_use_the_public_camel_case_contract(
    client: TestClient, db_session: Session
) -> None:
    run, _proposal = _pending_proposal(db_session, client)
    record_id = uuid4()
    finding = Finding(
        session_id=run.session_id,
        run_id=run.id,
        category="QUANTITY_DISCREPANCY",
        severity="HIGH",
        summary="Received quantity is lower than invoiced quantity.",
        evidence_refs=[
            {
                "record_type": "invoice_item",
                "record_id": str(record_id),
                "field_path": "quantities_and_price",
                "case_evidence_version": 1,
            }
        ],
    )
    empty_finding = Finding(
        session_id=run.session_id,
        run_id=run.id,
        category="HISTORICAL_EMPTY_REFERENCE_FIXTURE",
        severity="LOW",
        summary="Historical compatibility fixture with no references.",
        evidence_refs=[],
    )
    db_session.add_all([finding, empty_finding])
    db_session.commit()

    history_response = client.get(f"/api/v1/cases/{run.case_id}/investigations")
    direct_response = client.get(f"/api/v1/investigations/{run.id}/findings")

    assert history_response.status_code == 200
    assert direct_response.status_code == 200
    history_run = next(
        item for item in history_response.json()["data"] if item["id"] == str(run.id)
    )
    history_findings = {item["id"]: item for item in history_run["findings"]}
    direct_findings = {item["id"]: item for item in direct_response.json()}
    assert history_findings == direct_findings

    reference = direct_findings[str(finding.id)]["evidenceRefs"][0]
    assert reference == {
        "recordType": "invoice_item",
        "recordId": str(record_id),
        "fieldPath": "quantities_and_price",
        "caseEvidenceVersion": 1,
        "policyVersion": None,
    }
    assert not set(reference).intersection(
        {"record_type", "record_id", "field_path", "case_evidence_version", "policy_version"}
    )
    assert direct_findings[str(empty_finding.id)]["evidenceRefs"] == []

    foreign = TestClient(app)
    foreign.post("/api/v1/sessions")
    assert foreign.get(f"/api/v1/investigations/{run.id}/findings").status_code == 404
    foreign.close()


def test_approval_requires_csrf_and_execution_commits_actual_change(
    client: TestClient, db_session: Session
) -> None:
    _run, proposal = _pending_proposal(db_session, client)
    body = {"decision": "APPROVE", "actionDigest": proposal.action_digest}

    missing_guard = client.post(
        f"/api/v1/proposals/{proposal.id}/decisions",
        json=body,
        headers={"Idempotency-Key": "approval-1"},
    )
    approved = client.post(
        f"/api/v1/proposals/{proposal.id}/decisions",
        json=body,
        headers={**MUTATION_HEADERS, "Idempotency-Key": "approval-1"},
    )
    executed = client.post(f"/api/v1/proposals/{proposal.id}/execution", headers=MUTATION_HEADERS)
    repeated = client.post(f"/api/v1/proposals/{proposal.id}/execution", headers=MUTATION_HEADERS)

    assert missing_guard.status_code == 403
    assert approved.status_code == 200
    assert executed.status_code == 200
    assert executed.json() == repeated.json()
    assert executed.json()["result"]["after"]["invoiceStatus"] == "ON_HOLD"
    assert client.get("/api/v1/dashboard").json()["completedCaseCount"] == 1
    audit = client.get(f"/api/v1/cases/{proposal.case_id}/audit-events").json()["data"]
    assert [item["eventType"] for item in audit] == [
        "ACTION_EXECUTED",
        "PROPOSAL_APPROVED",
    ]


def test_cross_session_decision_and_unapproved_execution_are_rejected(
    client: TestClient, db_session: Session
) -> None:
    _run, proposal = _pending_proposal(db_session, client)
    unapproved = client.post(f"/api/v1/proposals/{proposal.id}/execution", headers=MUTATION_HEADERS)
    foreign = TestClient(app)
    foreign.post("/api/v1/sessions")
    cross_session = foreign.post(
        f"/api/v1/proposals/{proposal.id}/decisions",
        json={"decision": "APPROVE", "actionDigest": proposal.action_digest},
        headers={**MUTATION_HEADERS, "Idempotency-Key": "foreign-approval"},
    )
    foreign.close()

    assert unapproved.status_code == 409
    assert cross_session.status_code == 409


def test_cancellation_is_server_confirmed_and_invalidates_pending_proposal(
    client: TestClient, db_session: Session
) -> None:
    run, proposal = _pending_proposal(db_session, client)
    run.status = "RUNNING"
    run.model_calls = 0
    run.tool_calls = 0
    run.usage = None
    db_session.add_all(
        [
            RunEvent(
                session_id=run.session_id,
                run_id=run.id,
                sequence=3,
                event_type="model.call.started",
                payload={"call": 1},
            ),
            RunEvent(
                session_id=run.session_id,
                run_id=run.id,
                sequence=4,
                event_type="model.call.completed",
                payload={
                    "call": 1,
                    "latencyMs": 42,
                    "usage": {"totalTokens": 321},
                    "providerAttempts": 1,
                    "providerRetries": 0,
                    "usageComplete": True,
                },
            ),
            RunEvent(
                session_id=run.session_id,
                run_id=run.id,
                sequence=5,
                event_type="mcp.call.completed",
                payload={
                    "call": 1,
                    "tool": "get_invoice_context",
                    "status": "SUCCESS",
                    "durationMs": 7,
                },
            ),
        ]
    )
    db_session.commit()

    response = client.post(
        f"/api/v1/investigations/{run.id}/cancellation", headers=MUTATION_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"
    assert response.json()["modelCalls"] == 1
    assert response.json()["toolCalls"] == 1
    assert response.json()["usage"] == {
        "reportedTokens": 321,
        "knownReportedTokens": 321,
        "reportedUsageComplete": True,
        "providerAttempts": 1,
        "providerRetries": 0,
        "modelLatencyMs": 42,
        "toolLatencyMs": 7,
        "terminalReason": "CANCELLED_BY_USER",
    }
    db_session.expire_all()
    assert db_session.get(ActionProposal, proposal.id).state == "CANCELLED"
    assert (
        client.post(
            f"/api/v1/proposals/{proposal.id}/execution", headers=MUTATION_HEADERS
        ).status_code
        == 409
    )
