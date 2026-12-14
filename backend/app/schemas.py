from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.tools.schemas import EvidenceRecordType


def to_camel(value: str) -> str:
    first, *rest = value.split("_")
    return first + "".join(part.capitalize() for part in rest)


class ApiModel(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
    )


class SessionResponse(ApiModel):
    id: UUID
    expires_at: datetime


class DashboardResponse(ApiModel):
    case_count: int
    open_case_count: int
    completed_case_count: int
    verified_exposure: Decimal
    currency: str = "INR"


class Pagination(ApiModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int


class CaseSummary(ApiModel):
    id: UUID
    label: str
    title: str
    status: str
    invoice_number: str
    supplier_name: str
    invoice_amount: Decimal
    currency: str
    updated_at: datetime


class CaseListResponse(ApiModel):
    data: list[CaseSummary]
    pagination: Pagination


class CaseDetail(CaseSummary):
    evidence_version: int


class InvoiceLineResponse(ApiModel):
    id: UUID
    line_number: int
    description: str
    invoiced_quantity: Decimal
    unit_price: Decimal
    line_amount: Decimal


class InvoiceResponse(ApiModel):
    id: UUID
    invoice_number: str
    invoice_date: date
    currency: str
    total_amount: Decimal
    status: str
    bank_fingerprint_masked: str
    line_items: list[InvoiceLineResponse]


class PurchaseOrderLineResponse(ApiModel):
    id: UUID
    line_number: int
    sku: str
    description: str
    ordered_quantity: Decimal
    unit_price: Decimal


class PurchaseOrderResponse(ApiModel):
    id: UUID
    order_number: str
    ordered_at: date
    currency: str
    line_items: list[PurchaseOrderLineResponse]


class ReceiptLineResponse(ApiModel):
    id: UUID
    purchase_order_item_id: UUID
    received_quantity: Decimal


class ReceiptResponse(ApiModel):
    id: UUID
    receipt_reference: str
    received_at: date
    line_items: list[ReceiptLineResponse]


class ReceiptListResponse(ApiModel):
    data: list[ReceiptResponse]


class PaymentResponse(ApiModel):
    id: UUID
    payment_reference: str
    paid_at: date
    currency: str
    amount: Decimal
    state: str


class PaymentListResponse(ApiModel):
    data: list[PaymentResponse]


class SupplierResponse(ApiModel):
    id: UUID
    display_name: str
    bank_fingerprint_masked: str
    untrusted_note: str | None


class ErrorBody(ApiModel):
    code: str
    message: str
    details: list[dict] | None = None


class ErrorResponse(ApiModel):
    error: ErrorBody


class StartInvestigationRequest(ApiModel):
    objective: str = Field(
        default="Investigate this authorized procurement exception and recommend a safe next step.",
        min_length=10,
        max_length=500,
    )


class RunEventResponse(ApiModel):
    id: UUID
    sequence: int
    event_type: str
    payload: dict[str, Any]
    occurred_at: datetime


class EvidenceReferenceResponse(ApiModel):
    model_config = ConfigDict(extra="forbid")

    record_type: EvidenceRecordType
    record_id: UUID
    field_path: str = Field(min_length=1, max_length=120)
    case_evidence_version: int = Field(ge=1)
    policy_version: int | None = Field(default=None, ge=1)


class FindingResponse(ApiModel):
    id: UUID
    category: str
    severity: str
    summary: str
    amount: Decimal | None
    evidence_refs: list[EvidenceReferenceResponse]


class ProposalResponse(ApiModel):
    id: UUID
    action_type: str
    payload: dict[str, Any]
    action_digest: str
    state: str
    bound_evidence_version: int
    expires_at: datetime


class InvestigationResponse(ApiModel):
    id: UUID
    case_id: UUID
    status: str
    model_id: str | None
    model_calls: int
    tool_calls: int
    usage: dict[str, Any] | None
    cancellation_requested: bool
    started_at: datetime
    completed_at: datetime | None
    findings: list[FindingResponse] = Field(default_factory=list)
    proposal: ProposalResponse | None = None


class InvestigationListResponse(ApiModel):
    data: list[InvestigationResponse]


class ProposalDecisionRequest(ApiModel):
    decision: Literal["APPROVE", "REJECT"]
    action_digest: str = Field(min_length=64, max_length=64)


class ApprovalResponse(ApiModel):
    id: UUID
    proposal_id: UUID
    decision: str
    decided_at: datetime


class ExecutionResponse(ApiModel):
    proposal_id: UUID
    state: str
    result: dict[str, Any]


class AuditEventResponse(ApiModel):
    id: UUID
    case_id: UUID
    run_id: UUID | None
    proposal_id: UUID | None
    actor_type: str
    event_type: str
    details: dict[str, Any]
    occurred_at: datetime


class AuditListResponse(ApiModel):
    data: list[AuditEventResponse]
