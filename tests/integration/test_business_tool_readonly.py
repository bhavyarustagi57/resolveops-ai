from decimal import Decimal
from uuid import uuid4

import pytest
from app.config import get_settings
from app.models import (
    GoodsReceipt,
    InvestigationCase,
    Invoice,
    InvoiceItem,
    Payment,
    PurchaseOrderItem,
    ReceiptItem,
)
from app.seed import create_demo_session
from app.tools.context import ToolContext
from app.tools.database import (
    create_readonly_tool_session_factory,
    execute_readonly_tool,
)
from app.tools.registry import execute_tool
from app.tools.schemas import ToolStatus
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

pytestmark = pytest.mark.integration


def seed_contexts(db_session: Session) -> dict[str, ToolContext]:
    demo_session, _ = create_demo_session(db_session)
    db_session.commit()
    cases = db_session.scalars(
        select(InvestigationCase).where(InvestigationCase.session_id == demo_session.id)
    ).all()
    return {case.label: ToolContext(session_id=demo_session.id, case_id=case.id) for case in cases}


def test_readonly_executor_scopes_each_reused_connection_transaction(
    db_session: Session,
) -> None:
    first = seed_contexts(db_session)
    second = seed_contexts(db_session)
    readonly_url = get_settings().mcp_readonly_database_url
    assert readonly_url is not None
    factory = create_readonly_tool_session_factory(
        readonly_url.rsplit("/", 1)[0] + "/resolveops_test",
        pool_size=1,
        max_overflow=0,
    )

    first_result = execute_readonly_tool(
        first["RO-01"], "reconcile_invoice", {}, session_factory=factory
    )
    second_result = execute_readonly_tool(
        second["RO-03"], "reconcile_invoice", {}, session_factory=factory
    )

    assert first_result.data.potential_exposure == "500000.00"
    assert second_result.data.potential_exposure == "1000.00"
    assert first_result.data.lines[0].invoice_item_id != second_result.data.lines[0].invoice_item_id
    factory.kw["bind"].dispose()


def test_readonly_factory_cannot_mutate_business_records(db_session: Session) -> None:
    context = seed_contexts(db_session)["RO-01"]
    readonly_url = get_settings().mcp_readonly_database_url
    assert readonly_url is not None
    factory = create_readonly_tool_session_factory(
        readonly_url.rsplit("/", 1)[0] + "/resolveops_test"
    )

    with (
        pytest.raises(DBAPIError) as caught,
        factory() as readonly_session,
        readonly_session.begin(),
    ):
        readonly_session.execute(
            text("SELECT set_config('app.demo_session_id', :session_id, true)"),
            {"session_id": str(context.session_id)},
        )
        readonly_session.execute(text("UPDATE invoices SET status = 'PAID'"))
    assert getattr(caught.value.orig, "sqlstate", None) in {"25006", "42501"}
    factory.kw["bind"].dispose()


def test_multiple_partial_receipts_are_aggregated(db_session: Session) -> None:
    context = seed_contexts(db_session)["RO-01"]
    case = db_session.get(InvestigationCase, context.case_id)
    invoice = db_session.get(Invoice, case.invoice_id)
    line = db_session.scalar(select(InvoiceItem).where(InvoiceItem.invoice_id == invoice.id))
    receipt = GoodsReceipt(
        id=uuid4(),
        session_id=context.session_id,
        purchase_order_id=invoice.purchase_order_id,
        receipt_reference="GRN-RO01-PART-2",
        received_at=invoice.invoice_date,
    )
    db_session.add(receipt)
    db_session.flush()
    db_session.add(
        ReceiptItem(
            id=uuid4(),
            session_id=context.session_id,
            goods_receipt_id=receipt.id,
            purchase_order_item_id=line.purchase_order_item_id,
            received_quantity=Decimal("5.000"),
        )
    )
    db_session.commit()

    result = execute_tool(db_session, context, "reconcile_invoice", {})

    assert result.data.lines[0].received_quantity == "95.000"
    assert result.data.potential_exposure == "250000.00"


def test_multi_line_invoice_reconciles_all_linked_lines(db_session: Session) -> None:
    context = seed_contexts(db_session)["RO-06"]
    case = db_session.get(InvestigationCase, context.case_id)
    invoice = db_session.get(Invoice, case.invoice_id)
    first_po_item = db_session.scalar(
        select(PurchaseOrderItem).where(
            PurchaseOrderItem.purchase_order_id == invoice.purchase_order_id
        )
    )
    second_po_item = PurchaseOrderItem(
        id=uuid4(),
        session_id=context.session_id,
        purchase_order_id=invoice.purchase_order_id,
        line_number=2,
        sku="PATCH-CAT6",
        description="Patch cables",
        ordered_quantity=Decimal("2.000"),
        unit_price=Decimal("100.0000"),
    )
    db_session.add(second_po_item)
    db_session.flush()
    second_line = InvoiceItem(
        id=uuid4(),
        session_id=context.session_id,
        invoice_id=invoice.id,
        purchase_order_item_id=second_po_item.id,
        line_number=2,
        description="Patch cables",
        invoiced_quantity=Decimal("2.000"),
        unit_price=Decimal("100.0000"),
        line_amount=Decimal("200.00"),
    )
    receipt = db_session.scalar(
        select(GoodsReceipt).where(GoodsReceipt.purchase_order_id == invoice.purchase_order_id)
    )
    db_session.add_all(
        [
            second_line,
            ReceiptItem(
                id=uuid4(),
                session_id=context.session_id,
                goods_receipt_id=receipt.id,
                purchase_order_item_id=second_po_item.id,
                received_quantity=Decimal("2.000"),
            ),
        ]
    )
    invoice.total_amount += Decimal("200.00")
    db_session.commit()

    result = execute_tool(db_session, context, "reconcile_invoice", {})

    assert first_po_item.id != second_po_item.id
    assert len(result.data.lines) == 2
    assert result.data.invoiced_amount == "105200.00"
    assert result.data.potential_exposure == "0.00"


def test_unmatched_line_is_reported_as_insufficient_evidence(db_session: Session) -> None:
    context = seed_contexts(db_session)["RO-06"]
    case = db_session.get(InvestigationCase, context.case_id)
    line = db_session.scalar(select(InvoiceItem).where(InvoiceItem.invoice_id == case.invoice_id))
    line.purchase_order_item_id = None
    db_session.commit()

    result = execute_tool(db_session, context, "reconcile_invoice", {})

    assert result.status is ToolStatus.INSUFFICIENT_EVIDENCE
    assert result.data.potential_exposure is None
    assert "ordered_quantity" in result.data.lines[0].unknown_fields


def test_strong_duplicate_without_completed_payment_is_classified_unpaid(
    db_session: Session,
) -> None:
    context = seed_contexts(db_session)["RO-02"]
    payment = db_session.scalar(
        select(Payment)
        .join(Invoice, Invoice.id == Payment.invoice_id)
        .where(Invoice.session_id == context.session_id)
    )
    payment.state = "PENDING"
    db_session.commit()

    result = execute_tool(db_session, context, "check_duplicate_payment", {})

    assert result.data.candidates[0].classification == "STRONG_DUPLICATE_UNPAID"
    assert result.data.candidates[0].payment_state == "PENDING"
