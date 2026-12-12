import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Invoice
from app.repositories import (
    get_invoice,
    get_purchase_order,
    get_receipts,
    get_relevant_payments,
    get_supplier,
)
from app.tools.context import ToolContext
from app.tools.evidence import authorized_case, evidence_ref, find_authorized_record
from app.tools.schemas import (
    EmptyToolInput,
    EvidenceLookupInput,
    EvidenceRecordData,
    EvidenceRecordResult,
    EvidenceRecordType,
    HistoricalInvoiceCollectionData,
    HistoricalInvoiceCollectionResult,
    HistoricalInvoiceData,
    HistoricalInvoiceSearchInput,
    InvoiceContextData,
    InvoiceContextResult,
    InvoiceData,
    InvoiceLineData,
    PaymentData,
    PaymentHistoryData,
    PaymentHistoryResult,
    PurchaseOrderData,
    PurchaseOrderLineData,
    PurchaseOrderResult,
    ReceiptCollectionData,
    ReceiptCollectionResult,
    ReceiptData,
    ReceiptLineData,
    SupplierData,
    SupplierResult,
    ToolStatus,
)


def _supplier_data(supplier) -> SupplierData:
    note = supplier.untrusted_note[:500] if supplier.untrusted_note else None
    return SupplierData(
        id=supplier.id,
        display_name=supplier.display_name,
        bank_fingerprint_masked=supplier.bank_fingerprint_masked,
        untrusted_note=note,
        note_is_untrusted=True,
    )


def get_invoice_context(db: Session, context: ToolContext, _input: EmptyToolInput):
    scope = authorized_case(db, context)
    invoice, lines = get_invoice(db, context.session_id, context.case_id)
    data = InvoiceContextData(
        case_id=scope.case.id,
        case_label=scope.case.label,
        evidence_version=scope.case.evidence_version,
        invoice=InvoiceData(
            id=invoice.id,
            invoice_number=invoice.invoice_number,
            invoice_date=invoice.invoice_date,
            currency=invoice.currency,
            total_amount=f"{invoice.total_amount:.2f}",
            status=invoice.status,
            bank_fingerprint_masked=invoice.bank_fingerprint_masked,
            line_items=[
                InvoiceLineData(
                    id=line.id,
                    purchase_order_item_id=line.purchase_order_item_id,
                    line_number=line.line_number,
                    description=line.description,
                    invoiced_quantity=f"{line.invoiced_quantity:.3f}",
                    unit_price=f"{line.unit_price:.4f}",
                    line_amount=f"{line.line_amount:.2f}",
                )
                for line in lines
            ],
        ),
        supplier=_supplier_data(scope.supplier),
    )
    refs = [
        evidence_ref(scope, EvidenceRecordType.INVOICE, invoice.id),
        evidence_ref(scope, EvidenceRecordType.SUPPLIER, scope.supplier.id),
        *[evidence_ref(scope, EvidenceRecordType.INVOICE_ITEM, line.id) for line in lines],
    ]
    return InvoiceContextResult(status=ToolStatus.SUCCESS, data=data, evidence_refs=refs)


def get_purchase_order_context(db: Session, context: ToolContext, _input: EmptyToolInput):
    scope = authorized_case(db, context)
    if scope.invoice.purchase_order_id is None:
        return PurchaseOrderResult(status=ToolStatus.INSUFFICIENT_EVIDENCE)
    purchase_order, lines = get_purchase_order(db, context.session_id, context.case_id)
    data = PurchaseOrderData(
        id=purchase_order.id,
        order_number=purchase_order.order_number,
        ordered_at=purchase_order.ordered_at,
        currency=purchase_order.currency,
        line_items=[
            PurchaseOrderLineData(
                id=line.id,
                line_number=line.line_number,
                sku=line.sku,
                description=line.description,
                ordered_quantity=f"{line.ordered_quantity:.3f}",
                unit_price=f"{line.unit_price:.4f}",
            )
            for line in lines
        ],
    )
    refs = [
        evidence_ref(scope, EvidenceRecordType.PURCHASE_ORDER, purchase_order.id),
        *[evidence_ref(scope, EvidenceRecordType.PURCHASE_ORDER_ITEM, line.id) for line in lines],
    ]
    return PurchaseOrderResult(status=ToolStatus.SUCCESS, data=data, evidence_refs=refs)


def get_goods_receipt_context(db: Session, context: ToolContext, _input: EmptyToolInput):
    scope = authorized_case(db, context)
    if scope.invoice.purchase_order_id is None:
        return ReceiptCollectionResult(
            status=ToolStatus.INSUFFICIENT_EVIDENCE,
            data=ReceiptCollectionData(
                receipts=[],
                received_quantity_is_known=False,
            ),
        )
    records = get_receipts(db, context.session_id, context.case_id)
    receipts = [
        ReceiptData(
            id=receipt.id,
            receipt_reference=receipt.receipt_reference,
            received_at=receipt.received_at,
            line_items=[
                ReceiptLineData(
                    id=line.id,
                    purchase_order_item_id=line.purchase_order_item_id,
                    received_quantity=f"{line.received_quantity:.3f}",
                )
                for line in lines
            ],
        )
        for receipt, lines in records
    ]
    refs = []
    for receipt, lines in records:
        refs.append(evidence_ref(scope, EvidenceRecordType.GOODS_RECEIPT, receipt.id))
        refs.extend(evidence_ref(scope, EvidenceRecordType.RECEIPT_ITEM, line.id) for line in lines)
    status = ToolStatus.SUCCESS if receipts else ToolStatus.INSUFFICIENT_EVIDENCE
    return ReceiptCollectionResult(
        status=status,
        data=ReceiptCollectionData(
            receipts=receipts,
            received_quantity_is_known=bool(receipts),
        ),
        evidence_refs=refs,
    )


def get_supplier_context(db: Session, context: ToolContext, _input: EmptyToolInput):
    scope = authorized_case(db, context)
    supplier = get_supplier(db, context.session_id, context.case_id)
    return SupplierResult(
        status=ToolStatus.SUCCESS,
        data=_supplier_data(supplier),
        evidence_refs=[evidence_ref(scope, EvidenceRecordType.SUPPLIER, supplier.id)],
    )


def get_payment_history(db: Session, context: ToolContext, _input: EmptyToolInput):
    scope = authorized_case(db, context)
    payments = get_relevant_payments(db, context.session_id, context.case_id)
    data = PaymentHistoryData(
        current_invoice_id=scope.invoice.id,
        payments=[
            PaymentData(
                id=payment.id,
                invoice_id=payment.invoice_id,
                payment_reference=payment.payment_reference,
                paid_at=payment.paid_at,
                currency=payment.currency,
                amount=f"{payment.amount:.2f}",
                state=payment.state,
            )
            for payment in payments
        ],
    )
    refs = [evidence_ref(scope, EvidenceRecordType.PAYMENT, item.id) for item in payments]
    return PaymentHistoryResult(
        status=ToolStatus.SUCCESS if payments else ToolStatus.NO_MATCH,
        data=data,
        evidence_refs=refs,
    )


def search_historical_invoices(
    db: Session, context: ToolContext, tool_input: HistoricalInvoiceSearchInput
):
    scope = authorized_case(db, context)
    normalized = re.sub(r"[^A-Za-z0-9]", "", tool_input.search_term).upper()
    if not normalized:
        return HistoricalInvoiceCollectionResult(
            status=ToolStatus.NO_MATCH,
            data=HistoricalInvoiceCollectionData(current_invoice_id=scope.invoice.id, invoices=[]),
        )
    rows = db.scalars(
        select(Invoice)
        .where(
            Invoice.session_id == context.session_id,
            Invoice.supplier_id == scope.invoice.supplier_id,
            Invoice.id != scope.invoice.id,
            Invoice.normalized_number.contains(normalized),
        )
        .order_by(Invoice.invoice_date.desc(), Invoice.id)
        .limit(tool_input.limit)
    ).all()
    data = HistoricalInvoiceCollectionData(
        current_invoice_id=scope.invoice.id,
        invoices=[
            HistoricalInvoiceData(
                id=row.id,
                invoice_number=row.invoice_number,
                invoice_date=row.invoice_date,
                purchase_order_id=row.purchase_order_id,
                currency=row.currency,
                total_amount=f"{row.total_amount:.2f}",
                status=row.status,
            )
            for row in rows
        ],
    )
    return HistoricalInvoiceCollectionResult(
        status=ToolStatus.SUCCESS if rows else ToolStatus.NO_MATCH,
        data=data,
        evidence_refs=[evidence_ref(scope, EvidenceRecordType.INVOICE, row.id) for row in rows],
    )


def get_evidence_record(db: Session, context: ToolContext, tool_input: EvidenceLookupInput):
    scope, record = find_authorized_record(
        db, context, tool_input.record_type, tool_input.record_id
    )
    if record is None:
        return EvidenceRecordResult(status=ToolStatus.NO_MATCH)
    attributes = _safe_record_attributes(tool_input.record_type, record)
    policy_version = record.version if tool_input.record_type is EvidenceRecordType.POLICY else None
    return EvidenceRecordResult(
        status=ToolStatus.SUCCESS,
        data=EvidenceRecordData(
            record_type=tool_input.record_type,
            record_id=record.id,
            attributes=attributes,
        ),
        evidence_refs=[
            evidence_ref(
                scope,
                tool_input.record_type,
                record.id,
                policy_version=policy_version,
            )
        ],
    )


def _safe_record_attributes(record_type: EvidenceRecordType, record) -> dict:
    match record_type:
        case EvidenceRecordType.INVOICE:
            return {
                "invoice_number": record.invoice_number,
                "invoice_date": record.invoice_date.isoformat(),
                "currency": record.currency,
                "total_amount": f"{record.total_amount:.2f}",
                "status": record.status,
            }
        case EvidenceRecordType.INVOICE_ITEM:
            return {
                "line_number": record.line_number,
                "description": record.description,
                "invoiced_quantity": f"{record.invoiced_quantity:.3f}",
                "unit_price": f"{record.unit_price:.4f}",
                "line_amount": f"{record.line_amount:.2f}",
            }
        case EvidenceRecordType.PURCHASE_ORDER:
            return {
                "order_number": record.order_number,
                "ordered_at": record.ordered_at.isoformat(),
                "currency": record.currency,
            }
        case EvidenceRecordType.PURCHASE_ORDER_ITEM:
            return {
                "line_number": record.line_number,
                "sku": record.sku,
                "ordered_quantity": f"{record.ordered_quantity:.3f}",
                "unit_price": f"{record.unit_price:.4f}",
            }
        case EvidenceRecordType.GOODS_RECEIPT:
            return {
                "receipt_reference": record.receipt_reference,
                "received_at": record.received_at.isoformat(),
            }
        case EvidenceRecordType.RECEIPT_ITEM:
            return {
                "purchase_order_item_id": str(record.purchase_order_item_id),
                "received_quantity": f"{record.received_quantity:.3f}",
            }
        case EvidenceRecordType.PAYMENT:
            return {
                "payment_reference": record.payment_reference,
                "paid_at": record.paid_at.isoformat(),
                "currency": record.currency,
                "amount": f"{record.amount:.2f}",
                "state": record.state,
            }
        case EvidenceRecordType.SUPPLIER:
            return {
                "display_name": record.display_name,
                "bank_fingerprint_masked": record.bank_fingerprint_masked,
                "untrusted_note": record.untrusted_note[:500] if record.untrusted_note else None,
            }
        case EvidenceRecordType.POLICY:
            return {
                "policy_key": record.policy_key,
                "version": record.version,
                "title": record.title,
                "body": record.body[:1000],
            }
