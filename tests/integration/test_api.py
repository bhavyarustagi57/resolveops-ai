from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from app.main import app
from app.models import AgentRun, DemoSession, Finding, InvestigationCase
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

pytestmark = pytest.mark.integration


@pytest.fixture()
def client(db_session: Session) -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


def initialize(client: TestClient) -> dict:
    response = client.post("/api/v1/sessions")
    assert response.status_code == 201
    return response.json()


def test_health_and_readiness(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}

    ready = client.get("/ready")

    assert ready.status_code == 200
    assert ready.json() == {"status": "ready", "database": "postgresql"}


def test_session_initialization_sets_protected_cookie(client: TestClient) -> None:
    response = client.post("/api/v1/sessions")

    assert response.status_code == 201
    assert set(response.json()) == {"id", "expiresAt"}
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "resolveops_session=" in cookie


def test_protected_endpoint_requires_valid_session(client: TestClient) -> None:
    response = client.get("/api/v1/cases")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"


def test_dashboard_and_paginated_case_list_come_from_database(client: TestClient) -> None:
    initialize(client)

    dashboard = client.get("/api/v1/dashboard")
    cases = client.get("/api/v1/cases", params={"page": 1, "pageSize": 3})

    assert dashboard.json() == {
        "caseCount": 8,
        "openCaseCount": 8,
        "completedCaseCount": 0,
        "verifiedExposure": "0.00",
        "currency": "INR",
    }
    assert cases.status_code == 200
    assert len(cases.json()["data"]) == 3
    assert cases.json()["pagination"] == {
        "page": 1,
        "pageSize": 3,
        "totalItems": 8,
        "totalPages": 3,
    }


def test_dashboard_exposure_uses_latest_reconciliation_components_without_double_counting(
    client: TestClient, db_session: Session
) -> None:
    session_id = initialize(client)["id"]
    cases = db_session.query(InvestigationCase).filter_by(session_id=session_id).limit(2).all()
    now = datetime.now(UTC)

    old_run = AgentRun(
        session_id=session_id,
        case_id=cases[0].id,
        base_evidence_version=1,
        status="COMPLETED",
        model_calls=1,
        tool_calls=1,
        started_at=now - timedelta(minutes=2),
    )
    latest_run = AgentRun(
        session_id=session_id,
        case_id=cases[0].id,
        base_evidence_version=1,
        status="AWAITING_APPROVAL",
        model_calls=1,
        tool_calls=1,
        started_at=now - timedelta(minutes=1),
    )
    bank_run = AgentRun(
        session_id=session_id,
        case_id=cases[1].id,
        base_evidence_version=1,
        status="COMPLETED",
        model_calls=1,
        tool_calls=1,
        started_at=now,
    )
    db_session.add_all([old_run, latest_run, bank_run])
    db_session.flush()
    db_session.add_all(
        [
            Finding(
                session_id=session_id,
                run_id=old_run.id,
                category="QUANTITY_DISCREPANCY",
                severity="HIGH",
                summary="Superseded run",
                amount=Decimal("999.00"),
                evidence_refs=[],
            ),
            Finding(
                session_id=session_id,
                run_id=latest_run.id,
                category="QUANTITY_VARIANCE",
                severity="HIGH",
                summary="Quantity component",
                amount=Decimal("60800.00"),
                evidence_refs=[],
            ),
            Finding(
                session_id=session_id,
                run_id=latest_run.id,
                category="PRICE_DISCREPANCY",
                severity="HIGH",
                summary="Price component",
                amount=Decimal("25200.00"),
                evidence_refs=[],
            ),
            Finding(
                session_id=session_id,
                run_id=latest_run.id,
                category="DUPLICATE_PAYMENT",
                severity="HIGH",
                summary="Separate duplicate risk",
                amount=Decimal("120000.00"),
                evidence_refs=[],
            ),
            Finding(
                session_id=session_id,
                run_id=bank_run.id,
                category="SUPPLIER_BANK_MISMATCH",
                severity="HIGH",
                summary="Unquantified banking risk",
                amount=None,
                evidence_refs=[],
            ),
        ]
    )
    db_session.commit()

    response = client.get("/api/v1/dashboard")

    assert response.status_code == 200
    assert response.json()["verifiedExposure"] == "86000.00"


def test_case_search_and_detail(client: TestClient) -> None:
    initialize(client)

    listed = client.get("/api/v1/cases", params={"search": "RO-01"}).json()["data"]
    detail = client.get(f"/api/v1/cases/{listed[0]['id']}")

    assert [item["label"] for item in listed] == ["RO-01"]
    assert detail.status_code == 200
    assert detail.json()["label"] == "RO-01"
    assert detail.json()["invoiceAmount"] == "5000000.00"
    assert detail.json()["evidenceVersion"] == 1


def test_case_business_record_endpoints(client: TestClient) -> None:
    initialize(client)
    case_id = client.get("/api/v1/cases", params={"search": "RO-01"}).json()["data"][0]["id"]

    invoice = client.get(f"/api/v1/cases/{case_id}/invoice")
    purchase_order = client.get(f"/api/v1/cases/{case_id}/purchase-order")
    receipts = client.get(f"/api/v1/cases/{case_id}/goods-receipts")
    payments = client.get(f"/api/v1/cases/{case_id}/payments")
    supplier = client.get(f"/api/v1/cases/{case_id}/supplier")

    assert invoice.json()["totalAmount"] == "5000000.00"
    assert invoice.json()["lineItems"][0]["invoicedQuantity"] == "100.000"
    assert purchase_order.json()["lineItems"][0]["orderedQuantity"] == "100.000"
    assert receipts.json()["data"][0]["lineItems"][0]["receivedQuantity"] == "90.000"
    assert payments.json() == {"data": []}
    assert supplier.json()["bankFingerprintMasked"].startswith("****")
    assert "tokenHash" not in supplier.json()


def test_foreign_case_identifier_is_not_accessible(client: TestClient) -> None:
    initialize(client)
    foreign_client = TestClient(app)
    initialize(foreign_client)
    foreign_case_id = foreign_client.get("/api/v1/cases").json()["data"][0]["id"]

    response = client.get(f"/api/v1/cases/{foreign_case_id}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "CASE_NOT_FOUND"
    foreign_client.close()


def test_invalid_and_missing_identifiers_have_structured_errors(client: TestClient) -> None:
    initialize(client)

    malformed = client.get("/api/v1/cases/not-a-uuid")
    missing = client.get(f"/api/v1/cases/{uuid4()}")

    assert malformed.status_code == 422
    assert malformed.json()["error"]["code"] == "VALIDATION_ERROR"
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "CASE_NOT_FOUND"


def test_pagination_limit_is_enforced(client: TestClient) -> None:
    initialize(client)

    response = client.get("/api/v1/cases", params={"pageSize": 101})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_security_headers_are_present(client: TestClient) -> None:
    response = client.get("/health")

    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["permissions-policy"] == "camera=(), microphone=(), geolocation=()"


def test_tampered_session_cookie_is_rejected(client: TestClient) -> None:
    initialize(client)
    client.cookies.clear()
    client.cookies.set("resolveops_session", "tampered")

    response = client.get("/api/v1/cases")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"


def test_missing_receipt_is_returned_as_an_empty_collection(client: TestClient) -> None:
    initialize(client)
    case_id = client.get("/api/v1/cases", params={"search": "RO-04"}).json()["data"][0]["id"]

    response = client.get(f"/api/v1/cases/{case_id}/goods-receipts")

    assert response.status_code == 200
    assert response.json() == {"data": []}


def test_duplicate_scenario_returns_relevant_historical_payment(client: TestClient) -> None:
    initialize(client)
    case_id = client.get("/api/v1/cases", params={"search": "RO-02"}).json()["data"][0]["id"]

    response = client.get(f"/api/v1/cases/{case_id}/payments")

    assert response.status_code == 200
    assert response.json()["data"][0]["state"] == "COMPLETED"
    assert response.json()["data"][0]["amount"] == "120000.00"


def test_openapi_document_is_available(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "ResolveOps AI API"


def test_expired_database_session_is_rejected(client: TestClient, db_session: Session) -> None:
    session_id = initialize(client)["id"]
    demo_session = db_session.get(DemoSession, session_id)
    assert demo_session is not None
    demo_session.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db_session.commit()

    response = client.get("/api/v1/cases")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"


def test_session_creation_limit_returns_structured_429(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.api import routes

    monkeypatch.setattr(routes.settings, "session_creation_limit", 1)
    first = client.post("/api/v1/sessions")
    second = client.post("/api/v1/sessions")

    assert first.status_code == 201
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "SESSION_LIMIT_REACHED"


def test_request_correlation_and_docs_specific_csp(client: TestClient) -> None:
    health = client.get("/health", headers={"X-Request-ID": "qa-request-1"})
    docs = client.get("/docs")

    assert health.headers["X-Request-ID"] == "qa-request-1"
    assert health.headers["Content-Security-Policy"] == "default-src 'none'; frame-ancestors 'none'"
    assert docs.status_code == 200
    assert "https://cdn.jsdelivr.net" in docs.headers["Content-Security-Policy"]


def test_frontend_and_api_receive_distinct_csp(client: TestClient) -> None:
    frontend = client.get("/")
    api = client.get("/api/v1/cases")

    assert frontend.status_code == 200
    assert "script-src 'self'" in frontend.headers["Content-Security-Policy"]
    assert api.headers["Content-Security-Policy"] == "default-src 'none'; frame-ancestors 'none'"


def test_oversized_request_body_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/v1/sessions",
        content="x" * 65537,
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 413
