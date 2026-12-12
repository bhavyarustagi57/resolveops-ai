from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response, status
from sqlalchemy import text

from app.admission import enforce_session_admission
from app.api.dependencies import CurrentSession, DbSession, cookie_manager
from app.api.investigations import router as investigation_router
from app.config import get_settings
from app.repositories import (
    dashboard_counts,
    get_case_context,
    get_invoice,
    get_purchase_order,
    get_receipts,
    get_relevant_payments,
    get_supplier,
    list_cases,
)
from app.schemas import (
    CaseDetail,
    CaseListResponse,
    CaseSummary,
    DashboardResponse,
    InvoiceLineResponse,
    InvoiceResponse,
    Pagination,
    PaymentListResponse,
    PaymentResponse,
    PurchaseOrderLineResponse,
    PurchaseOrderResponse,
    ReceiptLineResponse,
    ReceiptListResponse,
    ReceiptResponse,
    SessionResponse,
    SupplierResponse,
)
from app.seed import create_demo_session

router = APIRouter()
api = APIRouter(prefix="/api/v1")
settings = get_settings()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def readiness(db: DbSession) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ready", "database": "postgresql"}


@api.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def initialize_session(response: Response, db: DbSession) -> SessionResponse:
    enforce_session_admission(
        db,
        max_active=settings.max_active_demo_sessions,
        creation_limit=settings.session_creation_limit,
        window_seconds=settings.session_creation_window_seconds,
    )
    demo_session, opaque_token = create_demo_session(db)
    db.commit()
    response.set_cookie(
        key="resolveops_session",
        value=cookie_manager.sign(opaque_token),
        max_age=settings.session_max_age_seconds,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    return SessionResponse.model_validate(demo_session)


@api.get("/dashboard", response_model=DashboardResponse)
def dashboard(db: DbSession, current: CurrentSession) -> DashboardResponse:
    total, open_count, completed, exposure = dashboard_counts(db, current.id)
    return DashboardResponse(
        case_count=total,
        open_case_count=open_count,
        completed_case_count=completed,
        verified_exposure=Decimal(exposure).quantize(Decimal("0.01")),
    )


@api.get("/cases", response_model=CaseListResponse)
def cases(
    db: DbSession,
    current: CurrentSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(max_length=80)] = None,
    status_filter: Annotated[str | None, Query(alias="status", max_length=24)] = None,
) -> CaseListResponse:
    result = list_cases(
        db,
        current.id,
        page=page,
        page_size=page_size,
        search=search,
        status=status_filter,
    )
    data = [
        CaseSummary(
            id=case.id,
            label=case.label,
            title=case.title,
            status=case.status,
            invoice_number=invoice.invoice_number,
            supplier_name=supplier.display_name,
            invoice_amount=invoice.total_amount,
            currency=invoice.currency,
            updated_at=case.updated_at,
        )
        for case, invoice, supplier in result.rows
    ]
    return CaseListResponse(
        data=data,
        pagination=Pagination(
            page=page,
            page_size=page_size,
            total_items=result.total_items,
            total_pages=result.total_pages,
        ),
    )


@api.get("/cases/{case_id}", response_model=CaseDetail)
def case_detail(case_id: UUID, db: DbSession, current: CurrentSession) -> CaseDetail:
    case, invoice, supplier = get_case_context(db, current.id, case_id)
    return CaseDetail(
        id=case.id,
        label=case.label,
        title=case.title,
        status=case.status,
        evidence_version=case.evidence_version,
        invoice_number=invoice.invoice_number,
        supplier_name=supplier.display_name,
        invoice_amount=invoice.total_amount,
        currency=invoice.currency,
        updated_at=case.updated_at,
    )


@api.get("/cases/{case_id}/invoice", response_model=InvoiceResponse)
def invoice(case_id: UUID, db: DbSession, current: CurrentSession) -> InvoiceResponse:
    record, lines = get_invoice(db, current.id, case_id)
    return InvoiceResponse(
        id=record.id,
        invoice_number=record.invoice_number,
        invoice_date=record.invoice_date,
        currency=record.currency,
        total_amount=record.total_amount,
        status=record.status,
        bank_fingerprint_masked=record.bank_fingerprint_masked,
        line_items=[InvoiceLineResponse.model_validate(line) for line in lines],
    )


@api.get("/cases/{case_id}/purchase-order", response_model=PurchaseOrderResponse)
def purchase_order(case_id: UUID, db: DbSession, current: CurrentSession) -> PurchaseOrderResponse:
    record, lines = get_purchase_order(db, current.id, case_id)
    return PurchaseOrderResponse(
        id=record.id,
        order_number=record.order_number,
        ordered_at=record.ordered_at,
        currency=record.currency,
        line_items=[PurchaseOrderLineResponse.model_validate(line) for line in lines],
    )


@api.get("/cases/{case_id}/goods-receipts", response_model=ReceiptListResponse)
def goods_receipts(case_id: UUID, db: DbSession, current: CurrentSession) -> ReceiptListResponse:
    records = get_receipts(db, current.id, case_id)
    return ReceiptListResponse(
        data=[
            ReceiptResponse(
                id=receipt.id,
                receipt_reference=receipt.receipt_reference,
                received_at=receipt.received_at,
                line_items=[ReceiptLineResponse.model_validate(line) for line in lines],
            )
            for receipt, lines in records
        ]
    )


@api.get("/cases/{case_id}/payments", response_model=PaymentListResponse)
def payments(case_id: UUID, db: DbSession, current: CurrentSession) -> PaymentListResponse:
    return PaymentListResponse(
        data=[
            PaymentResponse.model_validate(payment)
            for payment in get_relevant_payments(db, current.id, case_id)
        ]
    )


@api.get("/cases/{case_id}/supplier", response_model=SupplierResponse)
def supplier(case_id: UUID, db: DbSession, current: CurrentSession) -> SupplierResponse:
    return SupplierResponse.model_validate(get_supplier(db, current.id, case_id))


api.include_router(investigation_router)
router.include_router(api)
