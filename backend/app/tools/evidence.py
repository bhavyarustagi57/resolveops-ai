from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    GoodsReceipt,
    InvestigationCase,
    Invoice,
    InvoiceItem,
    Payment,
    PolicyDocument,
    PurchaseOrder,
    PurchaseOrderItem,
    ReceiptItem,
    Supplier,
)
from app.tools.context import ToolContext
from app.tools.schemas import EvidenceRecordType, EvidenceReference


class ToolAuthorizationError(Exception):
    pass


ALLOWED_EVIDENCE_FIELDS = {
    EvidenceRecordType.INVOICE: {"record", "total_amount", "bank_fingerprint_masked"},
    EvidenceRecordType.INVOICE_ITEM: {"record", "quantities_and_price"},
    EvidenceRecordType.PURCHASE_ORDER: {"record"},
    EvidenceRecordType.PURCHASE_ORDER_ITEM: {"record", "quantity_and_price"},
    EvidenceRecordType.GOODS_RECEIPT: {"record"},
    EvidenceRecordType.RECEIPT_ITEM: {"record", "received_quantity"},
    EvidenceRecordType.PAYMENT: {"record"},
    EvidenceRecordType.SUPPLIER: {"record", "bank_fingerprint_masked"},
    EvidenceRecordType.POLICY: {"record", "body"},
}


@dataclass(frozen=True, slots=True)
class AuthorizedCase:
    case: InvestigationCase
    invoice: Invoice
    supplier: Supplier


def authorized_case(db: Session, context: ToolContext) -> AuthorizedCase:
    row = db.execute(
        select(InvestigationCase, Invoice, Supplier)
        .join(Invoice, Invoice.id == InvestigationCase.invoice_id)
        .join(Supplier, Supplier.id == Invoice.supplier_id)
        .where(
            InvestigationCase.session_id == context.session_id,
            InvestigationCase.id == context.case_id,
            Invoice.session_id == context.session_id,
            Supplier.session_id == context.session_id,
        )
    ).one_or_none()
    if row is None:
        raise ToolAuthorizationError
    case, invoice, supplier = row
    return AuthorizedCase(case=case, invoice=invoice, supplier=supplier)


def evidence_ref(
    scope: AuthorizedCase,
    record_type: EvidenceRecordType,
    record_id,
    field_path: str = "record",
    *,
    policy_version: int | None = None,
) -> EvidenceReference:
    return EvidenceReference(
        record_type=record_type,
        record_id=record_id,
        field_path=field_path,
        case_evidence_version=scope.case.evidence_version,
        policy_version=policy_version,
    )


def find_authorized_record(
    db: Session,
    context: ToolContext,
    record_type: EvidenceRecordType,
    record_id,
) -> tuple[AuthorizedCase, Any | None]:
    scope = authorized_case(db, context)
    session_id = context.session_id
    invoice = scope.invoice

    statements = {
        EvidenceRecordType.INVOICE: select(Invoice).where(
            Invoice.session_id == session_id,
            Invoice.id == record_id,
            Invoice.supplier_id == invoice.supplier_id,
        ),
        EvidenceRecordType.INVOICE_ITEM: (
            select(InvoiceItem)
            .join(Invoice, Invoice.id == InvoiceItem.invoice_id)
            .where(
                InvoiceItem.session_id == session_id,
                InvoiceItem.id == record_id,
                Invoice.session_id == session_id,
                Invoice.supplier_id == invoice.supplier_id,
            )
        ),
        EvidenceRecordType.PURCHASE_ORDER: select(PurchaseOrder).where(
            PurchaseOrder.session_id == session_id,
            PurchaseOrder.id == record_id,
            PurchaseOrder.id == invoice.purchase_order_id,
        ),
        EvidenceRecordType.PURCHASE_ORDER_ITEM: select(PurchaseOrderItem).where(
            PurchaseOrderItem.session_id == session_id,
            PurchaseOrderItem.id == record_id,
            PurchaseOrderItem.purchase_order_id == invoice.purchase_order_id,
        ),
        EvidenceRecordType.GOODS_RECEIPT: select(GoodsReceipt).where(
            GoodsReceipt.session_id == session_id,
            GoodsReceipt.id == record_id,
            GoodsReceipt.purchase_order_id == invoice.purchase_order_id,
        ),
        EvidenceRecordType.RECEIPT_ITEM: (
            select(ReceiptItem)
            .join(GoodsReceipt, GoodsReceipt.id == ReceiptItem.goods_receipt_id)
            .where(
                ReceiptItem.session_id == session_id,
                ReceiptItem.id == record_id,
                GoodsReceipt.session_id == session_id,
                GoodsReceipt.purchase_order_id == invoice.purchase_order_id,
            )
        ),
        EvidenceRecordType.PAYMENT: (
            select(Payment)
            .join(Invoice, Invoice.id == Payment.invoice_id)
            .where(
                Payment.session_id == session_id,
                Payment.id == record_id,
                Invoice.session_id == session_id,
                Invoice.supplier_id == invoice.supplier_id,
            )
        ),
        EvidenceRecordType.SUPPLIER: select(Supplier).where(
            Supplier.session_id == session_id,
            Supplier.id == record_id,
            Supplier.id == invoice.supplier_id,
        ),
        EvidenceRecordType.POLICY: select(PolicyDocument).where(PolicyDocument.id == record_id),
    }
    return scope, db.scalar(statements[record_type])


def validate_evidence_references(
    db: Session, context: ToolContext, references: list[EvidenceReference]
) -> bool:
    if not references:
        return False
    for reference in references:
        if reference.field_path not in ALLOWED_EVIDENCE_FIELDS[reference.record_type]:
            return False
        scope, record = find_authorized_record(
            db, context, reference.record_type, reference.record_id
        )
        if record is None or reference.case_evidence_version != scope.case.evidence_version:
            return False
        if (
            reference.record_type is EvidenceRecordType.POLICY
            and reference.policy_version != record.version
        ):
            return False
    return True
