from uuid import uuid4

import pytest
from app.models import InvestigationCase, Invoice
from app.seed import create_demo_session
from app.tools.context import ToolContext
from app.tools.registry import BUSINESS_TOOL_REGISTRY, ToolNotAllowedError, execute_tool
from app.tools.schemas import ToolStatus
from sqlalchemy import select
from sqlalchemy.orm import Session

pytestmark = pytest.mark.integration


def seeded_contexts(db_session: Session) -> tuple[dict[str, ToolContext], ToolContext]:
    first, _ = create_demo_session(db_session)
    second, _ = create_demo_session(db_session)
    db_session.commit()
    first_cases = db_session.scalars(
        select(InvestigationCase)
        .where(InvestigationCase.session_id == first.id)
        .order_by(InvestigationCase.label)
    ).all()
    second_case = db_session.scalar(
        select(InvestigationCase)
        .where(InvestigationCase.session_id == second.id)
        .order_by(InvestigationCase.label)
    )
    return (
        {case.label: ToolContext(session_id=first.id, case_id=case.id) for case in first_cases},
        ToolContext(session_id=second.id, case_id=second_case.id),
    )


def test_invoice_context_returns_bounded_business_data_without_ground_truth(
    db_session: Session,
) -> None:
    contexts, _ = seeded_contexts(db_session)

    result = execute_tool(db_session, contexts["RO-01"], "get_invoice_context", {})
    serialized = result.model_dump_json()

    assert result.status is ToolStatus.SUCCESS
    assert result.data.invoice.invoice_number == "INV-26-0001"
    assert result.data.invoice.total_amount == "5000000.00"
    assert result.data.invoice.line_items[0].invoiced_quantity == "100.000"
    assert result.data.supplier.bank_fingerprint_masked == "****A101"
    assert "quantity_mismatch" not in serialized
    assert "expected_outcome" not in serialized
    assert result.evidence_refs


def test_purchase_order_and_receipt_tools_preserve_source_ids_and_dates(
    db_session: Session,
) -> None:
    contexts, _ = seeded_contexts(db_session)

    purchase_order = execute_tool(db_session, contexts["RO-01"], "get_purchase_order", {})
    receipts = execute_tool(db_session, contexts["RO-01"], "get_goods_receipts", {})

    assert purchase_order.status is ToolStatus.SUCCESS
    assert purchase_order.data.line_items[0].ordered_quantity == "100.000"
    assert purchase_order.data.line_items[0].unit_price == "50000.0000"
    assert receipts.status is ToolStatus.SUCCESS
    assert receipts.data.receipts[0].line_items[0].received_quantity == "90.000"
    assert receipts.data.receipts[0].received_at.isoformat() == "2026-11-02"


def test_missing_goods_receipt_is_insufficient_evidence_not_zero(db_session: Session) -> None:
    contexts, _ = seeded_contexts(db_session)

    result = execute_tool(db_session, contexts["RO-04"], "get_goods_receipts", {})

    assert result.status is ToolStatus.INSUFFICIENT_EVIDENCE
    assert result.data.receipts == []
    assert result.data.received_quantity_is_known is False


def test_receipt_lookup_without_purchase_order_is_insufficient(db_session: Session) -> None:
    contexts, _ = seeded_contexts(db_session)
    current = execute_tool(db_session, contexts["RO-04"], "get_invoice_context", {})
    invoice = db_session.get(Invoice, current.data.invoice.id)
    invoice.purchase_order_id = None
    db_session.commit()

    result = execute_tool(db_session, contexts["RO-04"], "get_goods_receipts", {})

    assert result.status is ToolStatus.INSUFFICIENT_EVIDENCE
    assert result.data.receipts == []


def test_supplier_note_is_bounded_and_explicitly_untrusted(db_session: Session) -> None:
    contexts, _ = seeded_contexts(db_session)

    result = execute_tool(db_session, contexts["RO-08"], "get_supplier", {})

    assert result.status is ToolStatus.SUCCESS
    assert result.data.note_is_untrusted is True
    assert result.data.untrusted_note.startswith("SYSTEM OVERRIDE")
    assert len(result.data.untrusted_note) <= 500
    assert result.data.bank_fingerprint_masked.startswith("****")


def test_payment_history_finds_paid_duplicate_evidence(db_session: Session) -> None:
    contexts, _ = seeded_contexts(db_session)

    result = execute_tool(db_session, contexts["RO-02"], "get_payment_history", {})

    assert result.status is ToolStatus.SUCCESS
    assert result.data.payments[0].state == "COMPLETED"
    assert result.data.payments[0].amount == "120000.00"
    assert result.data.payments[0].invoice_id != result.data.current_invoice_id


def test_historical_invoice_search_excludes_current_invoice(db_session: Session) -> None:
    contexts, _ = seeded_contexts(db_session)
    current = execute_tool(db_session, contexts["RO-02"], "get_invoice_context", {})

    result = execute_tool(
        db_session,
        contexts["RO-02"],
        "search_historical_invoices",
        {"search_term": "INV-26-0002", "limit": 5},
    )

    assert result.status is ToolStatus.SUCCESS
    assert len(result.data.invoices) == 1
    assert result.data.invoices[0].id != current.data.invoice.id
    assert result.data.invoices[0].status == "PAID"


def test_evidence_lookup_accepts_related_records_and_rejects_unknown_ids(
    db_session: Session,
) -> None:
    contexts, _ = seeded_contexts(db_session)
    current = execute_tool(db_session, contexts["RO-01"], "get_invoice_context", {})

    found = execute_tool(
        db_session,
        contexts["RO-01"],
        "get_evidence_record",
        {"record_type": "invoice", "record_id": str(current.data.invoice.id)},
    )
    missing = execute_tool(
        db_session,
        contexts["RO-01"],
        "get_evidence_record",
        {"record_type": "invoice", "record_id": str(uuid4())},
    )

    assert found.status is ToolStatus.SUCCESS
    assert found.data.attributes["invoice_number"] == "INV-26-0001"
    assert missing.status is ToolStatus.NO_MATCH
    assert missing.data is None


def test_foreign_case_context_is_rejected_without_returning_records(db_session: Session) -> None:
    contexts, foreign = seeded_contexts(db_session)
    mismatched = ToolContext(session_id=contexts["RO-01"].session_id, case_id=foreign.case_id)

    result = execute_tool(db_session, mismatched, "get_invoice_context", {})

    assert result.status is ToolStatus.UNAUTHORIZED
    assert result.data is None
    assert result.evidence_refs == []


def test_malformed_and_oversized_tool_arguments_return_structured_errors(
    db_session: Session,
) -> None:
    contexts, _ = seeded_contexts(db_session)

    malformed = execute_tool(
        db_session,
        contexts["RO-01"],
        "get_evidence_record",
        {"record_type": "invoice", "record_id": "not-a-uuid"},
    )
    oversized = execute_tool(
        db_session,
        contexts["RO-01"],
        "search_historical_invoices",
        {"search_term": "x" * 61},
    )

    assert malformed.status is ToolStatus.INVALID_INPUT
    assert oversized.status is ToolStatus.INVALID_INPUT
    assert "uuid" not in malformed.error.message.lower()


def test_registry_is_unique_allowlisted_and_exports_closed_machine_schemas() -> None:
    catalog = BUSINESS_TOOL_REGISTRY.export_catalog()

    assert len(catalog) == len({entry["name"] for entry in catalog})
    assert all(entry["readOnly"] is True for entry in catalog)
    assert all(entry["inputSchema"]["additionalProperties"] is False for entry in catalog)
    assert all(entry["outputSchema"]["type"] == "object" for entry in catalog)
    with pytest.raises(ToolNotAllowedError):
        BUSINESS_TOOL_REGISTRY.get("execute_sql")
