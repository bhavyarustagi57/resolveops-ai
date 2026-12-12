from datetime import date
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class ToolModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EmptyToolInput(ToolModel):
    pass


BoundedQuery = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=2, max_length=120),
]


class PolicySearchInput(ToolModel):
    query: BoundedQuery
    limit: int = Field(default=3, ge=1, le=3)


class HistoricalInvoiceSearchInput(ToolModel):
    search_term: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=2, max_length=60),
    ]
    limit: int = Field(default=5, ge=1, le=10)


class EvidenceRecordType(StrEnum):
    INVOICE = "invoice"
    INVOICE_ITEM = "invoice_item"
    PURCHASE_ORDER = "purchase_order"
    PURCHASE_ORDER_ITEM = "purchase_order_item"
    GOODS_RECEIPT = "goods_receipt"
    RECEIPT_ITEM = "receipt_item"
    PAYMENT = "payment"
    SUPPLIER = "supplier"
    POLICY = "policy"


class EvidenceLookupInput(ToolModel):
    record_type: EvidenceRecordType
    record_id: UUID


class ToolStatus(StrEnum):
    SUCCESS = "SUCCESS"
    NO_MATCH = "NO_MATCH"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    INVALID_INPUT = "INVALID_INPUT"
    UNAUTHORIZED = "UNAUTHORIZED"
    OPERATIONAL_FAILURE = "OPERATIONAL_FAILURE"


class ToolError(ToolModel):
    code: str
    message: str


class EvidenceReference(ToolModel):
    record_type: EvidenceRecordType
    record_id: UUID
    field_path: Annotated[str, StringConstraints(min_length=1, max_length=120)]
    case_evidence_version: int = Field(ge=1)
    policy_version: int | None = Field(default=None, ge=1)


class SupplierData(ToolModel):
    id: UUID
    display_name: str
    bank_fingerprint_masked: str
    untrusted_note: str | None
    note_is_untrusted: bool = True


class InvoiceLineData(ToolModel):
    id: UUID
    purchase_order_item_id: UUID | None
    line_number: int
    description: str
    invoiced_quantity: str
    unit_price: str
    line_amount: str


class InvoiceData(ToolModel):
    id: UUID
    invoice_number: str
    invoice_date: date
    currency: str
    total_amount: str
    status: str
    bank_fingerprint_masked: str
    line_items: list[InvoiceLineData]


class InvoiceContextData(ToolModel):
    case_id: UUID
    case_label: str
    evidence_version: int
    invoice: InvoiceData
    supplier: SupplierData


class PurchaseOrderLineData(ToolModel):
    id: UUID
    line_number: int
    sku: str
    description: str
    ordered_quantity: str
    unit_price: str


class PurchaseOrderData(ToolModel):
    id: UUID
    order_number: str
    ordered_at: date
    currency: str
    line_items: list[PurchaseOrderLineData]


class ReceiptLineData(ToolModel):
    id: UUID
    purchase_order_item_id: UUID
    received_quantity: str


class ReceiptData(ToolModel):
    id: UUID
    receipt_reference: str
    received_at: date
    line_items: list[ReceiptLineData]


class ReceiptCollectionData(ToolModel):
    receipts: list[ReceiptData]
    received_quantity_is_known: bool


class PaymentData(ToolModel):
    id: UUID
    invoice_id: UUID
    payment_reference: str
    paid_at: date
    currency: str
    amount: str
    state: str


class PaymentHistoryData(ToolModel):
    current_invoice_id: UUID
    payments: list[PaymentData]


class HistoricalInvoiceData(ToolModel):
    id: UUID
    invoice_number: str
    invoice_date: date
    purchase_order_id: UUID | None
    currency: str
    total_amount: str
    status: str


class HistoricalInvoiceCollectionData(ToolModel):
    current_invoice_id: UUID
    invoices: list[HistoricalInvoiceData]


EvidenceAttribute = str | int | bool | None


class EvidenceRecordData(ToolModel):
    record_type: EvidenceRecordType
    record_id: UUID
    attributes: dict[str, EvidenceAttribute]


class ToolResult[ResultData: BaseModel](ToolModel):
    status: ToolStatus
    data: ResultData | None = None
    evidence_refs: list[EvidenceReference] = Field(default_factory=list, max_length=100)
    error: ToolError | None = None


class InvoiceContextResult(ToolResult[InvoiceContextData]):
    pass


class PurchaseOrderResult(ToolResult[PurchaseOrderData]):
    pass


class ReceiptCollectionResult(ToolResult[ReceiptCollectionData]):
    pass


class SupplierResult(ToolResult[SupplierData]):
    pass


class PaymentHistoryResult(ToolResult[PaymentHistoryData]):
    pass


class HistoricalInvoiceCollectionResult(ToolResult[HistoricalInvoiceCollectionData]):
    pass


class EvidenceRecordResult(ToolResult[EvidenceRecordData]):
    pass


class ReconciliationLineData(ToolModel):
    invoice_item_id: UUID
    purchase_order_item_id: UUID | None
    status: str
    ordered_quantity: str | None
    invoiced_quantity: str
    received_quantity: str | None
    accepted_quantity: str | None = None
    supported_quantity: str | None
    agreed_unit_price: str | None
    invoiced_unit_price: str
    quantity_difference: str | None
    unit_price_difference: str | None
    expected_payable_amount: str | None
    invoiced_amount: str
    quantity_exposure: str | None
    price_exposure: str | None
    potential_exposure: str | None
    unknown_fields: list[str]


class ReconciliationData(ToolModel):
    currency: str | None
    is_complete: bool
    invoiced_amount: str
    expected_payable_amount: str | None
    known_potential_exposure: str
    potential_exposure: str | None
    amount_actually_paid: str
    lines: list[ReconciliationLineData]
    unknown_fields: list[str] = Field(default_factory=list)


class ReconciliationToolResult(ToolResult[ReconciliationData]):
    pass


class DuplicateCandidateData(ToolModel):
    invoice_id: UUID
    invoice_number: str
    invoice_date: date
    currency: str
    total_amount: str
    classification: str
    match_signals: list[str]
    payment_id: UUID | None
    payment_state: str | None
    payment_amount: str | None


class DuplicateCheckData(ToolModel):
    current_invoice_id: UUID
    candidates: list[DuplicateCandidateData] = Field(max_length=10)


class DuplicateCheckResult(ToolResult[DuplicateCheckData]):
    pass


class BankComparisonData(ToolModel):
    supplier_id: UUID
    invoice_id: UUID
    authorized_fingerprint_masked: str | None
    invoice_fingerprint_masked: str | None
    comparison_status: str
    requires_independent_verification: bool
    limitation: str


class BankComparisonResult(ToolResult[BankComparisonData]):
    pass


class PolicyMatchData(ToolModel):
    policy_id: UUID
    policy_key: str
    version: int
    title: str
    relevant_section: str
    rule_text: str
    source_reference: str
    retrieval_score: int = Field(ge=1)
    matching_terms: list[str]


class PolicySearchData(ToolModel):
    query: str
    matches: list[PolicyMatchData] = Field(max_length=3)


class PolicySearchResult(ToolResult[PolicySearchData]):
    pass
