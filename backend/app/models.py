from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base


class DemoSession(Base):
    __tablename__ = "demo_sessions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        UniqueConstraint("session_id", "business_key"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    business_key: Mapped[str] = mapped_column(String(40))
    display_name: Mapped[str] = mapped_column(String(160))
    bank_fingerprint_masked: Mapped[str] = mapped_column(String(32))
    untrusted_note: Mapped[str | None] = mapped_column(Text)


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        UniqueConstraint("session_id", "order_number"),
        ForeignKeyConstraint(
            ["session_id", "supplier_id"],
            ["suppliers.session_id", "suppliers.id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint("currency = 'INR'", name="ck_purchase_orders_currency_inr"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    supplier_id: Mapped[UUID]
    order_number: Mapped[str] = mapped_column(String(40))
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    ordered_at: Mapped[date] = mapped_column(Date)


class PurchaseOrderItem(Base):
    __tablename__ = "purchase_order_items"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        UniqueConstraint("purchase_order_id", "line_number"),
        ForeignKeyConstraint(
            ["session_id", "purchase_order_id"],
            ["purchase_orders.session_id", "purchase_orders.id"],
            ondelete="CASCADE",
        ),
        CheckConstraint("ordered_quantity >= 0", name="ck_po_items_quantity_nonnegative"),
        CheckConstraint("unit_price >= 0", name="ck_po_items_price_nonnegative"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    purchase_order_id: Mapped[UUID]
    line_number: Mapped[int] = mapped_column(Integer)
    sku: Mapped[str] = mapped_column(String(50))
    description: Mapped[str] = mapped_column(String(240))
    ordered_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4))


class Invoice(Base):
    __tablename__ = "invoices"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        ForeignKeyConstraint(
            ["session_id", "supplier_id"],
            ["suppliers.session_id", "suppliers.id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["session_id", "purchase_order_id"],
            ["purchase_orders.session_id", "purchase_orders.id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint("currency = 'INR'", name="ck_invoices_currency_inr"),
        CheckConstraint("total_amount >= 0", name="ck_invoices_amount_nonnegative"),
        Index("ix_invoices_duplicate_lookup", "session_id", "supplier_id", "normalized_number"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    supplier_id: Mapped[UUID]
    purchase_order_id: Mapped[UUID | None]
    invoice_number: Mapped[str] = mapped_column(String(60))
    normalized_number: Mapped[str] = mapped_column(String(60))
    invoice_date: Mapped[date] = mapped_column(Date)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    status: Mapped[str] = mapped_column(String(24), default="PENDING_REVIEW")
    bank_fingerprint_masked: Mapped[str] = mapped_column(String(32))


class InvoiceItem(Base):
    __tablename__ = "invoice_items"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        UniqueConstraint("invoice_id", "line_number"),
        ForeignKeyConstraint(
            ["session_id", "invoice_id"],
            ["invoices.session_id", "invoices.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["session_id", "purchase_order_item_id"],
            ["purchase_order_items.session_id", "purchase_order_items.id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint("invoiced_quantity >= 0", name="ck_invoice_items_quantity_nonnegative"),
        CheckConstraint("unit_price >= 0", name="ck_invoice_items_price_nonnegative"),
        CheckConstraint("line_amount >= 0", name="ck_invoice_items_amount_nonnegative"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    invoice_id: Mapped[UUID]
    purchase_order_item_id: Mapped[UUID | None]
    line_number: Mapped[int] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(String(240))
    invoiced_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    line_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))


class GoodsReceipt(Base):
    __tablename__ = "goods_receipts"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        UniqueConstraint("session_id", "receipt_reference"),
        ForeignKeyConstraint(
            ["session_id", "purchase_order_id"],
            ["purchase_orders.session_id", "purchase_orders.id"],
            ondelete="RESTRICT",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    purchase_order_id: Mapped[UUID]
    receipt_reference: Mapped[str] = mapped_column(String(50))
    received_at: Mapped[date] = mapped_column(Date)


class ReceiptItem(Base):
    __tablename__ = "receipt_items"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        UniqueConstraint("goods_receipt_id", "purchase_order_item_id"),
        ForeignKeyConstraint(
            ["session_id", "goods_receipt_id"],
            ["goods_receipts.session_id", "goods_receipts.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["session_id", "purchase_order_item_id"],
            ["purchase_order_items.session_id", "purchase_order_items.id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint("received_quantity >= 0", name="ck_receipt_items_quantity_nonnegative"),
        Index("ix_receipt_items_session_po_item", "session_id", "purchase_order_item_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    goods_receipt_id: Mapped[UUID]
    purchase_order_item_id: Mapped[UUID]
    received_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3))


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        UniqueConstraint("session_id", "payment_reference"),
        ForeignKeyConstraint(
            ["session_id", "invoice_id"],
            ["invoices.session_id", "invoices.id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint("amount >= 0", name="ck_payments_amount_nonnegative"),
        CheckConstraint("currency = 'INR'", name="ck_payments_currency_inr"),
        Index("ix_payments_session_invoice_state", "session_id", "invoice_id", "state"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    invoice_id: Mapped[UUID]
    payment_reference: Mapped[str] = mapped_column(String(60))
    paid_at: Mapped[date] = mapped_column(Date)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    state: Mapped[str] = mapped_column(String(20))


class PolicyDocument(Base):
    __tablename__ = "policy_documents"
    __table_args__ = (UniqueConstraint("policy_key", "version"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    policy_key: Mapped[str] = mapped_column(String(50))
    version: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text)
    tags: Mapped[list[str]] = mapped_column(JSON)
    effective_date: Mapped[date] = mapped_column(Date)


class InvestigationCase(Base):
    __tablename__ = "investigation_cases"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        UniqueConstraint("session_id", "label"),
        ForeignKeyConstraint(
            ["session_id", "invoice_id"],
            ["invoices.session_id", "invoices.id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint("evidence_version >= 1", name="ck_cases_evidence_version_positive"),
        Index("ix_cases_session_status_updated", "session_id", "status", "updated_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    invoice_id: Mapped[UUID]
    label: Mapped[str] = mapped_column(String(8))
    title: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(24), default="OPEN")
    evidence_version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AgentRun(Base):
    __tablename__ = "agent_runs"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        ForeignKeyConstraint(
            ["session_id", "case_id"],
            ["investigation_cases.session_id", "investigation_cases.id"],
            ondelete="CASCADE",
        ),
        CheckConstraint("model_calls >= 0 AND tool_calls >= 0", name="ck_runs_counts_nonnegative"),
        Index("ix_agent_runs_session_case", "session_id", "case_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    case_id: Mapped[UUID]
    base_evidence_version: Mapped[int]
    status: Mapped[str] = mapped_column(String(24))
    model_id: Mapped[str | None] = mapped_column(String(100))
    model_calls: Mapped[int] = mapped_column(Integer, default=0)
    tool_calls: Mapped[int] = mapped_column(Integer, default=0)
    usage: Mapped[dict | None] = mapped_column(JSON)
    cancellation_requested: Mapped[bool] = mapped_column(Boolean, default=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ToolExecution(Base):
    __tablename__ = "tool_executions"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        UniqueConstraint("run_id", "sequence"),
        ForeignKeyConstraint(
            ["session_id", "run_id"],
            ["agent_runs.session_id", "agent_runs.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    run_id: Mapped[UUID]
    sequence: Mapped[int]
    schema_version: Mapped[int] = mapped_column(default=1)
    tool_name: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(24))
    duration_ms: Mapped[int | None]
    sanitized_result: Mapped[dict | None] = mapped_column(JSON)


class RunEvent(Base):
    __tablename__ = "run_events"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        UniqueConstraint("run_id", "sequence"),
        ForeignKeyConstraint(
            ["session_id", "run_id"],
            ["agent_runs.session_id", "agent_runs.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    run_id: Mapped[UUID]
    sequence: Mapped[int]
    event_type: Mapped[str] = mapped_column(String(60))
    payload: Mapped[dict] = mapped_column(JSON)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        ForeignKeyConstraint(
            ["session_id", "run_id"],
            ["agent_runs.session_id", "agent_runs.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    run_id: Mapped[UUID]
    policy_id: Mapped[UUID | None] = mapped_column(ForeignKey("policy_documents.id"))
    category: Mapped[str] = mapped_column(String(50))
    severity: Mapped[str] = mapped_column(String(20))
    summary: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    evidence_refs: Mapped[list[str]] = mapped_column(JSON)


class ActionProposal(Base):
    __tablename__ = "action_proposals"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        UniqueConstraint("run_id"),
        ForeignKeyConstraint(
            ["session_id", "run_id"],
            ["agent_runs.session_id", "agent_runs.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["session_id", "case_id"],
            ["investigation_cases.session_id", "investigation_cases.id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    run_id: Mapped[UUID]
    case_id: Mapped[UUID]
    bound_evidence_version: Mapped[int]
    action_type: Mapped[str] = mapped_column(String(50))
    payload: Mapped[dict] = mapped_column(JSON)
    action_digest: Mapped[str] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(24))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Approval(Base):
    __tablename__ = "approvals"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        UniqueConstraint("proposal_id"),
        UniqueConstraint("session_id", "idempotency_key"),
        ForeignKeyConstraint(
            ["session_id", "proposal_id"],
            ["action_proposals.session_id", "action_proposals.id"],
            ondelete="RESTRICT",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    proposal_id: Mapped[UUID]
    idempotency_key: Mapped[str] = mapped_column(String(80))
    decision: Mapped[str] = mapped_column(String(20))
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (
        UniqueConstraint("session_id", "id"),
        ForeignKeyConstraint(
            ["session_id", "case_id"],
            ["investigation_cases.session_id", "investigation_cases.id"],
            ondelete="RESTRICT",
        ),
        Index("ix_audit_events_session_case_time", "session_id", "case_id", "occurred_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("demo_sessions.id", ondelete="CASCADE"))
    case_id: Mapped[UUID]
    run_id: Mapped[UUID | None] = mapped_column(ForeignKey("agent_runs.id", ondelete="SET NULL"))
    proposal_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("action_proposals.id", ondelete="SET NULL")
    )
    actor_type: Mapped[str] = mapped_column(String(24))
    event_type: Mapped[str] = mapped_column(String(60))
    details: Mapped[dict] = mapped_column(JSON)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
