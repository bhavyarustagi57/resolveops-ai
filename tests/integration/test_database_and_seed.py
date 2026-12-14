from decimal import Decimal

import pytest
from app.config import get_settings
from app.models import (
    DemoSession,
    InvestigationCase,
    Invoice,
    InvoiceItem,
    PolicyDocument,
    PurchaseOrderItem,
    ReceiptItem,
)
from app.seed import create_demo_session, seed_reference_data
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

pytestmark = pytest.mark.integration


def test_migration_created_all_foundational_tables(db_session: Session) -> None:
    table_names = set(db_session.execute(select(func.count()).select_from(DemoSession)).one())

    assert table_names == {0}


def test_reference_seed_is_idempotent(db_session: Session) -> None:
    seed_reference_data(db_session)
    seed_reference_data(db_session)
    db_session.commit()

    assert db_session.scalar(select(func.count()).select_from(PolicyDocument)) == 6


def test_each_demo_session_receives_eight_isolated_cases(db_session: Session) -> None:
    first, _ = create_demo_session(db_session)
    second, _ = create_demo_session(db_session)
    db_session.commit()

    first_labels = set(
        db_session.scalars(
            select(InvestigationCase.label).where(InvestigationCase.session_id == first.id)
        )
    )
    second_labels = set(
        db_session.scalars(
            select(InvestigationCase.label).where(InvestigationCase.session_id == second.id)
        )
    )

    assert first_labels == {f"RO-{number:02d}" for number in range(1, 9)}
    assert second_labels == first_labels
    assert first.id != second.id


def test_ro_01_preserves_approved_exact_values(db_session: Session) -> None:
    demo_session, _ = create_demo_session(db_session)
    db_session.commit()
    case = db_session.scalar(
        select(InvestigationCase).where(
            InvestigationCase.session_id == demo_session.id,
            InvestigationCase.label == "RO-01",
        )
    )
    invoice = db_session.get(Invoice, case.invoice_id)
    invoice_line = db_session.scalar(
        select(InvoiceItem).where(InvoiceItem.invoice_id == invoice.id)
    )
    po_line = db_session.get(PurchaseOrderItem, invoice_line.purchase_order_item_id)
    received = db_session.scalar(
        select(func.sum(ReceiptItem.received_quantity)).where(
            ReceiptItem.purchase_order_item_id == po_line.id
        )
    )

    assert po_line.ordered_quantity == Decimal("100.000")
    assert received == Decimal("90.000")
    assert invoice_line.invoiced_quantity == Decimal("100.000")
    assert po_line.unit_price == Decimal("50000.0000")
    assert invoice.total_amount == Decimal("5000000.00")


def test_database_rejects_negative_invoice_amount(db_session: Session) -> None:
    demo_session, _ = create_demo_session(db_session)
    db_session.flush()
    invoice = db_session.scalar(
        select(Invoice).where(Invoice.session_id == demo_session.id).limit(1)
    )
    invoice.total_amount = Decimal("-0.01")

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_readonly_role_is_scoped_to_the_server_selected_session(db_session: Session) -> None:
    first, _ = create_demo_session(db_session)
    second, _ = create_demo_session(db_session)
    db_session.commit()
    readonly_url = get_settings().mcp_readonly_database_url
    assert readonly_url is not None
    readonly_test_url = readonly_url.rsplit("/", 1)[0] + "/resolveops_test"
    readonly_engine = create_engine(readonly_test_url)

    with readonly_engine.begin() as connection:
        connection.execute(
            text("SELECT set_config('app.demo_session_id', :session_id, true)"),
            {"session_id": str(first.id)},
        )
        first_labels = (
            connection.execute(text("SELECT label FROM investigation_cases ORDER BY label"))
            .scalars()
            .all()
        )
        connection.execute(
            text("SELECT set_config('app.demo_session_id', :session_id, true)"),
            {"session_id": str(second.id)},
        )
        second_labels = (
            connection.execute(text("SELECT label FROM investigation_cases ORDER BY label"))
            .scalars()
            .all()
        )

    assert first_labels == [f"RO-{number:02d}" for number in range(1, 9)]
    assert second_labels == first_labels
    readonly_engine.dispose()


def test_readonly_role_cannot_write_procurement_records(db_session: Session) -> None:
    demo_session, _ = create_demo_session(db_session)
    db_session.commit()
    readonly_url = get_settings().mcp_readonly_database_url
    assert readonly_url is not None
    readonly_engine = create_engine(readonly_url.rsplit("/", 1)[0] + "/resolveops_test")

    with pytest.raises(DBAPIError) as caught, readonly_engine.begin() as connection:
        connection.execute(
            text("SELECT set_config('app.demo_session_id', :session_id, true)"),
            {"session_id": str(demo_session.id)},
        )
        connection.execute(text("UPDATE invoices SET status = 'PAID'"))
    assert getattr(caught.value.orig, "sqlstate", None) in {"25006", "42501"}

    readonly_engine.dispose()
