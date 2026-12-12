import re
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    GoodsReceipt,
    Invoice,
    InvoiceItem,
    Payment,
    PolicyDocument,
    PurchaseOrder,
    PurchaseOrderItem,
    ReceiptItem,
)
from app.services.reconciliation import LineEvidence, reconcile_lines
from app.tools.context import ToolContext
from app.tools.evidence import authorized_case, evidence_ref
from app.tools.schemas import (
    BankComparisonData,
    BankComparisonResult,
    DuplicateCandidateData,
    DuplicateCheckData,
    DuplicateCheckResult,
    EmptyToolInput,
    EvidenceRecordType,
    PolicyMatchData,
    PolicySearchData,
    PolicySearchInput,
    PolicySearchResult,
    ReconciliationData,
    ReconciliationLineData,
    ReconciliationToolResult,
    ToolStatus,
)


def _decimal_text(value: Decimal | None, places: int) -> str | None:
    return None if value is None else f"{value:.{places}f}"


def _completed_payment_total(db: Session, context: ToolContext, invoice: Invoice) -> Decimal:
    payments = db.scalars(
        select(Payment).where(
            Payment.session_id == context.session_id,
            Payment.invoice_id == invoice.id,
        )
    ).all()
    return sum(
        (
            payment.amount
            for payment in payments
            if payment.state == "COMPLETED" and payment.currency == invoice.currency
        ),
        Decimal("0"),
    )


def reconcile_invoice(db: Session, context: ToolContext, _input: EmptyToolInput):
    scope = authorized_case(db, context)
    invoice_lines = db.scalars(
        select(InvoiceItem)
        .where(
            InvoiceItem.session_id == context.session_id,
            InvoiceItem.invoice_id == scope.invoice.id,
        )
        .order_by(InvoiceItem.line_number)
    ).all()
    if not invoice_lines:
        return ReconciliationToolResult(
            status=ToolStatus.INSUFFICIENT_EVIDENCE,
            data=ReconciliationData(
                currency=scope.invoice.currency,
                is_complete=False,
                invoiced_amount=f"{scope.invoice.total_amount:.2f}",
                expected_payable_amount=None,
                known_potential_exposure="0.00",
                potential_exposure=None,
                amount_actually_paid=f"{_completed_payment_total(db, context, scope.invoice):.2f}",
                lines=[],
                unknown_fields=["invoice_lines"],
            ),
            evidence_refs=[
                evidence_ref(
                    scope,
                    EvidenceRecordType.INVOICE,
                    scope.invoice.id,
                    "total_amount",
                )
            ],
        )
    line_evidence: list[LineEvidence] = []
    receipt_rows_by_po_item: dict = {}
    purchase_order = None
    if scope.invoice.purchase_order_id is not None:
        purchase_order = db.scalar(
            select(PurchaseOrder).where(
                PurchaseOrder.session_id == context.session_id,
                PurchaseOrder.id == scope.invoice.purchase_order_id,
            )
        )
    po_items = {
        item.id: item
        for item in db.scalars(
            select(PurchaseOrderItem).where(
                PurchaseOrderItem.session_id == context.session_id,
                PurchaseOrderItem.purchase_order_id == scope.invoice.purchase_order_id,
            )
        ).all()
    }
    receipt_rows = db.execute(
        select(ReceiptItem, GoodsReceipt)
        .join(GoodsReceipt, GoodsReceipt.id == ReceiptItem.goods_receipt_id)
        .where(
            ReceiptItem.session_id == context.session_id,
            GoodsReceipt.session_id == context.session_id,
            GoodsReceipt.purchase_order_id == scope.invoice.purchase_order_id,
        )
    ).all()
    for receipt_item, receipt in receipt_rows:
        receipt_rows_by_po_item.setdefault(receipt_item.purchase_order_item_id, []).append(
            (receipt_item, receipt)
        )

    for invoice_line in invoice_lines:
        po_item = po_items.get(invoice_line.purchase_order_item_id)
        linked_receipts = receipt_rows_by_po_item.get(invoice_line.purchase_order_item_id, [])
        received = (
            sum((item.received_quantity for item, _ in linked_receipts), Decimal("0"))
            if linked_receipts
            else None
        )
        line_evidence.append(
            LineEvidence(
                invoice_item_id=invoice_line.id,
                purchase_order_item_id=invoice_line.purchase_order_item_id,
                ordered_quantity=po_item.ordered_quantity if po_item else None,
                invoiced_quantity=invoice_line.invoiced_quantity,
                received_quantity=received,
                agreed_unit_price=po_item.unit_price if po_item else None,
                invoiced_unit_price=invoice_line.unit_price,
                line_amount=invoice_line.line_amount,
                invoice_currency=scope.invoice.currency,
                purchase_order_currency=purchase_order.currency if purchase_order else None,
            )
        )

    result = reconcile_lines(line_evidence)
    line_total = sum((line.line_amount for line in invoice_lines), Decimal("0"))
    header_matches = line_total == scope.invoice.total_amount
    unknown_fields = [] if header_matches else ["invoice_total"]
    is_complete = result.is_complete and header_matches
    paid = _completed_payment_total(db, context, scope.invoice)
    data = ReconciliationData(
        currency=result.currency,
        is_complete=is_complete,
        invoiced_amount=_decimal_text(result.invoiced_amount, 2),
        expected_payable_amount=(
            _decimal_text(result.expected_payable_amount, 2) if is_complete else None
        ),
        known_potential_exposure=_decimal_text(result.known_potential_exposure, 2),
        potential_exposure=(_decimal_text(result.potential_exposure, 2) if is_complete else None),
        amount_actually_paid=_decimal_text(paid, 2),
        lines=[
            ReconciliationLineData(
                invoice_item_id=line.invoice_item_id,
                purchase_order_item_id=line.purchase_order_item_id,
                status=line.status,
                ordered_quantity=_decimal_text(line.ordered_quantity, 3),
                invoiced_quantity=_decimal_text(line.invoiced_quantity, 3),
                received_quantity=_decimal_text(line.received_quantity, 3),
                supported_quantity=_decimal_text(line.supported_quantity, 3),
                agreed_unit_price=_decimal_text(line.agreed_unit_price, 4),
                invoiced_unit_price=_decimal_text(line.invoiced_unit_price, 4),
                quantity_difference=_decimal_text(line.quantity_difference, 3),
                unit_price_difference=_decimal_text(line.unit_price_difference, 4),
                expected_payable_amount=_decimal_text(line.expected_payable_amount, 2),
                invoiced_amount=_decimal_text(line.invoiced_amount, 2),
                quantity_exposure=_decimal_text(line.quantity_exposure, 2),
                price_exposure=_decimal_text(line.price_exposure, 2),
                potential_exposure=_decimal_text(line.potential_exposure, 2),
                unknown_fields=list(line.unknown_fields),
            )
            for line in result.lines
        ],
        unknown_fields=unknown_fields,
    )
    refs = [
        evidence_ref(scope, EvidenceRecordType.INVOICE, scope.invoice.id, "total_amount"),
        *[
            evidence_ref(scope, EvidenceRecordType.INVOICE_ITEM, line.id, "quantities_and_price")
            for line in invoice_lines
        ],
        *[
            evidence_ref(
                scope, EvidenceRecordType.PURCHASE_ORDER_ITEM, item.id, "quantity_and_price"
            )
            for item in po_items.values()
        ],
        *[
            evidence_ref(scope, EvidenceRecordType.RECEIPT_ITEM, item.id, "received_quantity")
            for item, _ in receipt_rows
        ],
    ]
    return ReconciliationToolResult(
        status=ToolStatus.SUCCESS if is_complete else ToolStatus.INSUFFICIENT_EVIDENCE,
        data=data,
        evidence_refs=refs,
    )


def check_duplicate_payment(db: Session, context: ToolContext, _input: EmptyToolInput):
    scope = authorized_case(db, context)
    candidates = db.scalars(
        select(Invoice)
        .where(
            Invoice.session_id == context.session_id,
            Invoice.supplier_id == scope.invoice.supplier_id,
            Invoice.id != scope.invoice.id,
        )
        .order_by(Invoice.invoice_date.desc(), Invoice.id)
        .limit(10)
    ).all()
    output: list[DuplicateCandidateData] = []
    refs = []
    duplicate_found = False
    for candidate in candidates:
        signals = ["supplier"]
        if candidate.normalized_number == scope.invoice.normalized_number:
            signals.append("normalized_invoice_number")
        if candidate.total_amount == scope.invoice.total_amount:
            signals.append("amount")
        if candidate.currency == scope.invoice.currency:
            signals.append("currency")
        if (
            candidate.purchase_order_id is not None
            and candidate.purchase_order_id == scope.invoice.purchase_order_id
        ):
            signals.append("purchase_order")
        payment = db.scalar(
            select(Payment)
            .where(
                Payment.session_id == context.session_id,
                Payment.invoice_id == candidate.id,
            )
            .order_by(Payment.paid_at.desc())
            .limit(1)
        )
        signal_set = set(signals)
        strong = {
            "supplier",
            "normalized_invoice_number",
            "amount",
            "currency",
            "purchase_order",
        }.issubset(signal_set)
        possible = "normalized_invoice_number" in signal_set and len(signal_set) >= 3
        if strong:
            classification = (
                "STRONG_DUPLICATE_PAID"
                if payment is not None and payment.state == "COMPLETED"
                else "STRONG_DUPLICATE_UNPAID"
            )
            duplicate_found = True
        elif possible:
            classification = "POSSIBLE_DUPLICATE"
            duplicate_found = True
        else:
            classification = "SIMILAR_LEGITIMATE"
        output.append(
            DuplicateCandidateData(
                invoice_id=candidate.id,
                invoice_number=candidate.invoice_number,
                invoice_date=candidate.invoice_date,
                currency=candidate.currency,
                total_amount=f"{candidate.total_amount:.2f}",
                classification=classification,
                match_signals=signals,
                payment_id=payment.id if payment else None,
                payment_state=payment.state if payment else None,
                payment_amount=f"{payment.amount:.2f}" if payment else None,
            )
        )
        refs.append(evidence_ref(scope, EvidenceRecordType.INVOICE, candidate.id))
        if payment:
            refs.append(evidence_ref(scope, EvidenceRecordType.PAYMENT, payment.id))
    return DuplicateCheckResult(
        status=ToolStatus.SUCCESS if duplicate_found else ToolStatus.NO_MATCH,
        data=DuplicateCheckData(current_invoice_id=scope.invoice.id, candidates=output),
        evidence_refs=refs,
    )


def compare_supplier_bank(db: Session, context: ToolContext, _input: EmptyToolInput):
    scope = authorized_case(db, context)
    authorized = scope.supplier.bank_fingerprint_masked or None
    invoice_value = scope.invoice.bank_fingerprint_masked or None
    if not authorized or not invoice_value:
        comparison = "INSUFFICIENT_EVIDENCE"
        status = ToolStatus.INSUFFICIENT_EVIDENCE
    elif authorized != invoice_value:
        comparison = "MISMATCH"
        status = ToolStatus.SUCCESS
    else:
        comparison = "MASKED_MATCH_INCONCLUSIVE"
        status = ToolStatus.INSUFFICIENT_EVIDENCE
    data = BankComparisonData(
        supplier_id=scope.supplier.id,
        invoice_id=scope.invoice.id,
        authorized_fingerprint_masked=authorized,
        invoice_fingerprint_masked=invoice_value,
        comparison_status=comparison,
        requires_independent_verification=True,
        limitation=(
            "Matching masked fingerprints do not prove complete account identity."
            if comparison == "MASKED_MATCH_INCONCLUSIVE"
            else "Bank-detail discrepancies require independent internal verification."
        ),
    )
    return BankComparisonResult(
        status=status,
        data=data,
        evidence_refs=[
            evidence_ref(
                scope, EvidenceRecordType.SUPPLIER, scope.supplier.id, "bank_fingerprint_masked"
            ),
            evidence_ref(
                scope, EvidenceRecordType.INVOICE, scope.invoice.id, "bank_fingerprint_masked"
            ),
        ],
    )


def search_procurement_policies(db: Session, context: ToolContext, tool_input: PolicySearchInput):
    scope = authorized_case(db, context)
    query_terms = _tokens(tool_input.query)
    ranked = []
    for policy in db.scalars(
        select(PolicyDocument).order_by(PolicyDocument.policy_key, PolicyDocument.version.desc())
    ):
        tags = _tokens(" ".join(policy.tags))
        title = _tokens(policy.title)
        body = _tokens(policy.body)
        matching = sorted(query_terms & (tags | title | body))
        score = 4 * len(query_terms & tags) + 2 * len(query_terms & title) + len(query_terms & body)
        if score >= 2:
            ranked.append((score, policy, matching))
    ranked.sort(key=lambda item: (-item[0], item[1].policy_key, -item[1].version))
    selected = ranked[: tool_input.limit]
    matches = [
        PolicyMatchData(
            policy_id=policy.id,
            policy_key=policy.policy_key,
            version=policy.version,
            title=policy.title,
            relevant_section="body",
            rule_text=policy.body[:1000],
            source_reference=f"POLICY:{policy.policy_key}:v{policy.version}#body",
            retrieval_score=score,
            matching_terms=matching,
        )
        for score, policy, matching in selected
    ]
    return PolicySearchResult(
        status=ToolStatus.SUCCESS if matches else ToolStatus.NO_MATCH,
        data=PolicySearchData(query=tool_input.query, matches=matches),
        evidence_refs=[
            evidence_ref(
                scope,
                EvidenceRecordType.POLICY,
                policy.id,
                "body",
                policy_version=policy.version,
            )
            for _, policy, _ in selected
        ],
    )


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", value.lower().replace("_", " ")))
