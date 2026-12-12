from dataclasses import dataclass
from math import ceil
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.errors import case_not_found
from app.models import (
    AgentRun,
    Finding,
    GoodsReceipt,
    InvestigationCase,
    Invoice,
    InvoiceItem,
    Payment,
    PurchaseOrder,
    PurchaseOrderItem,
    ReceiptItem,
    Supplier,
)


@dataclass(slots=True)
class CasePage:
    rows: list
    total_items: int
    total_pages: int


def get_case_context(db: Session, session_id: UUID, case_id: UUID):
    row = db.execute(
        select(InvestigationCase, Invoice, Supplier)
        .join(Invoice, Invoice.id == InvestigationCase.invoice_id)
        .join(Supplier, Supplier.id == Invoice.supplier_id)
        .where(
            InvestigationCase.session_id == session_id,
            InvestigationCase.id == case_id,
            Invoice.session_id == session_id,
            Supplier.session_id == session_id,
        )
    ).one_or_none()
    if row is None:
        raise case_not_found()
    return row


def list_cases(
    db: Session,
    session_id: UUID,
    *,
    page: int,
    page_size: int,
    search: str | None,
    status: str | None,
) -> CasePage:
    filters = [InvestigationCase.session_id == session_id]
    if status:
        filters.append(InvestigationCase.status == status)
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                InvestigationCase.label.ilike(pattern),
                InvestigationCase.title.ilike(pattern),
                Invoice.invoice_number.ilike(pattern),
            )
        )
    base = (
        select(InvestigationCase, Invoice, Supplier)
        .join(Invoice, Invoice.id == InvestigationCase.invoice_id)
        .join(Supplier, Supplier.id == Invoice.supplier_id)
        .where(*filters)
    )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.execute(
        base.order_by(InvestigationCase.label).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return CasePage(rows=rows, total_items=total, total_pages=ceil(total / page_size))


def dashboard_counts(db: Session, session_id: UUID) -> tuple[int, int, int, object]:
    total = (
        db.scalar(
            select(func.count())
            .select_from(InvestigationCase)
            .where(InvestigationCase.session_id == session_id)
        )
        or 0
    )
    open_count = (
        db.scalar(
            select(func.count())
            .select_from(InvestigationCase)
            .where(
                InvestigationCase.session_id == session_id,
                InvestigationCase.status == "OPEN",
            )
        )
        or 0
    )
    completed = (
        db.scalar(
            select(func.count())
            .select_from(InvestigationCase)
            .where(
                InvestigationCase.session_id == session_id,
                InvestigationCase.status.in_(("COMPLETED", "ACTION_EXECUTED")),
            )
        )
        or 0
    )
    validated_states = ("AWAITING_APPROVAL", "COMPLETED", "APPROVED", "REJECTED")
    latest_validated_run = (
        select(
            AgentRun.id.label("run_id"),
            func.row_number()
            .over(
                partition_by=AgentRun.case_id,
                order_by=(AgentRun.started_at.desc(), AgentRun.id.desc()),
            )
            .label("position"),
        )
        .where(AgentRun.session_id == session_id, AgentRun.status.in_(validated_states))
        .subquery()
    )
    reconciliation_categories = (
        "QUANTITY_DISCREPANCY",
        "QUANTITY_MISMATCH",
        "QUANTITY_VARIANCE",
        "PRICE_DISCREPANCY",
        "PRICE_MISMATCH",
        "PRICE_VARIANCE",
    )
    verified_exposure = db.scalar(
        select(func.coalesce(func.sum(Finding.amount), 0))
        .join(latest_validated_run, latest_validated_run.c.run_id == Finding.run_id)
        .where(
            Finding.session_id == session_id,
            latest_validated_run.c.position == 1,
            Finding.category.in_(reconciliation_categories),
        )
    )
    return total, open_count, completed, verified_exposure


def get_invoice(db: Session, session_id: UUID, case_id: UUID):
    case, invoice, _ = get_case_context(db, session_id, case_id)
    lines = db.scalars(
        select(InvoiceItem)
        .where(InvoiceItem.session_id == session_id, InvoiceItem.invoice_id == invoice.id)
        .order_by(InvoiceItem.line_number)
    ).all()
    return invoice, lines


def get_purchase_order(db: Session, session_id: UUID, case_id: UUID):
    _, invoice, _ = get_case_context(db, session_id, case_id)
    if invoice.purchase_order_id is None:
        raise case_not_found()
    purchase_order = db.scalar(
        select(PurchaseOrder).where(
            PurchaseOrder.session_id == session_id,
            PurchaseOrder.id == invoice.purchase_order_id,
        )
    )
    lines = db.scalars(
        select(PurchaseOrderItem)
        .where(
            PurchaseOrderItem.session_id == session_id,
            PurchaseOrderItem.purchase_order_id == purchase_order.id,
        )
        .order_by(PurchaseOrderItem.line_number)
    ).all()
    return purchase_order, lines


def get_receipts(db: Session, session_id: UUID, case_id: UUID):
    purchase_order, _ = get_purchase_order(db, session_id, case_id)
    receipts = db.scalars(
        select(GoodsReceipt)
        .where(
            GoodsReceipt.session_id == session_id,
            GoodsReceipt.purchase_order_id == purchase_order.id,
        )
        .order_by(GoodsReceipt.received_at)
    ).all()
    return [
        (
            receipt,
            db.scalars(
                select(ReceiptItem).where(
                    ReceiptItem.session_id == session_id,
                    ReceiptItem.goods_receipt_id == receipt.id,
                )
            ).all(),
        )
        for receipt in receipts
    ]


def get_relevant_payments(db: Session, session_id: UUID, case_id: UUID):
    _, invoice, _ = get_case_context(db, session_id, case_id)
    return db.scalars(
        select(Payment)
        .join(Invoice, Invoice.id == Payment.invoice_id)
        .where(
            Payment.session_id == session_id,
            Invoice.session_id == session_id,
            Invoice.supplier_id == invoice.supplier_id,
            Invoice.normalized_number == invoice.normalized_number,
        )
        .order_by(Payment.paid_at.desc())
    ).all()


def get_supplier(db: Session, session_id: UUID, case_id: UUID) -> Supplier:
    _, _, supplier = get_case_context(db, session_id, case_id)
    return supplier
