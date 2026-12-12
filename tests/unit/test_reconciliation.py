from decimal import Decimal
from uuid import uuid4

from app.services.reconciliation import (
    LineEvidence,
    calculate_quantity_exposure,
    reconcile_lines,
)


def test_quantity_exposure_uses_exact_decimal_arithmetic() -> None:
    exposure = calculate_quantity_exposure(
        invoiced_quantity=Decimal("100.000"),
        received_quantity=Decimal("90.000"),
        unit_price=Decimal("50000.0000"),
    )

    assert exposure == Decimal("500000.00")


def test_quantity_exposure_never_reports_a_negative_amount() -> None:
    exposure = calculate_quantity_exposure(
        invoiced_quantity=Decimal("90.000"),
        received_quantity=Decimal("100.000"),
        unit_price=Decimal("50000.0000"),
    )

    assert exposure == Decimal("0.00")


def evidence(
    *,
    ordered: str | None = "100.000",
    invoiced: str = "100.000",
    received: str | None = "90.000",
    agreed_price: str | None = "50000.0000",
    invoiced_price: str = "50000.0000",
    line_amount: str = "5000000.00",
    invoice_currency: str = "INR",
    po_currency: str | None = "INR",
) -> LineEvidence:
    return LineEvidence(
        invoice_item_id=uuid4(),
        purchase_order_item_id=uuid4() if ordered is not None else None,
        ordered_quantity=Decimal(ordered) if ordered is not None else None,
        invoiced_quantity=Decimal(invoiced),
        received_quantity=Decimal(received) if received is not None else None,
        agreed_unit_price=Decimal(agreed_price) if agreed_price is not None else None,
        invoiced_unit_price=Decimal(invoiced_price),
        line_amount=Decimal(line_amount),
        invoice_currency=invoice_currency,
        purchase_order_currency=po_currency,
    )


def test_ro_01_reconciliation_reports_exact_quantity_exposure() -> None:
    result = reconcile_lines([evidence()])

    assert result.is_complete is True
    assert result.expected_payable_amount == Decimal("4500000.00")
    assert result.invoiced_amount == Decimal("5000000.00")
    assert result.potential_exposure == Decimal("500000.00")
    assert result.lines[0].quantity_exposure == Decimal("500000.00")
    assert result.lines[0].price_exposure == Decimal("0.00")


def test_unit_price_variance_uses_supported_quantity() -> None:
    result = reconcile_lines(
        [
            evidence(
                ordered="10.000",
                invoiced="10.000",
                received="10.000",
                agreed_price="900.0000",
                invoiced_price="1000.0000",
                line_amount="10000.00",
            )
        ]
    )

    assert result.potential_exposure == Decimal("1000.00")
    assert result.lines[0].price_exposure == Decimal("1000.00")


def test_quantity_and_price_variance_are_not_double_counted() -> None:
    result = reconcile_lines(
        [
            evidence(
                ordered="50.000",
                invoiced="50.000",
                received="42.000",
                agreed_price="7000.0000",
                invoiced_price="7600.0000",
                line_amount="380000.00",
            )
        ]
    )

    line = result.lines[0]
    assert line.quantity_exposure == Decimal("60800.00")
    assert line.price_exposure == Decimal("25200.00")
    assert line.potential_exposure == Decimal("86000.00")
    assert result.potential_exposure == Decimal("86000.00")


def test_missing_receipt_is_unknown_instead_of_zero() -> None:
    result = reconcile_lines([evidence(received=None)])

    assert result.is_complete is False
    assert result.expected_payable_amount is None
    assert result.potential_exposure is None
    assert result.known_potential_exposure == Decimal("0.00")
    assert "received_quantity" in result.lines[0].unknown_fields


def test_multi_line_reconciliation_sums_exact_known_amounts() -> None:
    result = reconcile_lines(
        [
            evidence(),
            evidence(
                ordered="10.000",
                invoiced="10.000",
                received="10.000",
                agreed_price="900.0000",
                invoiced_price="1000.0000",
                line_amount="10000.00",
            ),
        ]
    )

    assert result.invoiced_amount == Decimal("5010000.00")
    assert result.expected_payable_amount == Decimal("4509000.00")
    assert result.potential_exposure == Decimal("501000.00")


def test_currency_mismatch_prevents_aggregation() -> None:
    result = reconcile_lines([evidence(po_currency="USD")])

    assert result.is_complete is False
    assert result.currency is None
    assert result.potential_exposure is None
    assert "currency_mismatch" in result.lines[0].unknown_fields


def test_inconsistent_line_amount_is_not_treated_as_verified_exposure() -> None:
    result = reconcile_lines([evidence(line_amount="4999999.99")])

    assert result.is_complete is False
    assert result.potential_exposure is None
    assert "line_amount" in result.lines[0].unknown_fields


def test_zero_quantity_line_reconciles_without_division() -> None:
    result = reconcile_lines(
        [
            evidence(
                ordered="0.000",
                invoiced="0.000",
                received="0.000",
                agreed_price="10.0000",
                invoiced_price="10.0000",
                line_amount="0.00",
            )
        ]
    )

    assert result.is_complete is True
    assert result.expected_payable_amount == Decimal("0.00")
    assert result.potential_exposure == Decimal("0.00")
