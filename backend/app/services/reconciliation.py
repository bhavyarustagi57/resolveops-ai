from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

PAISE = Decimal("0.01")


@dataclass(frozen=True, slots=True)
class LineEvidence:
    invoice_item_id: UUID
    purchase_order_item_id: UUID | None
    ordered_quantity: Decimal | None
    invoiced_quantity: Decimal
    received_quantity: Decimal | None
    agreed_unit_price: Decimal | None
    invoiced_unit_price: Decimal
    line_amount: Decimal
    invoice_currency: str
    purchase_order_currency: str | None


@dataclass(frozen=True, slots=True)
class LineReconciliation:
    invoice_item_id: UUID
    purchase_order_item_id: UUID | None
    status: str
    ordered_quantity: Decimal | None
    invoiced_quantity: Decimal
    received_quantity: Decimal | None
    supported_quantity: Decimal | None
    agreed_unit_price: Decimal | None
    invoiced_unit_price: Decimal
    quantity_difference: Decimal | None
    unit_price_difference: Decimal | None
    expected_payable_amount: Decimal | None
    invoiced_amount: Decimal
    quantity_exposure: Decimal | None
    price_exposure: Decimal | None
    potential_exposure: Decimal | None
    unknown_fields: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ReconciliationResult:
    currency: str | None
    is_complete: bool
    invoiced_amount: Decimal
    expected_payable_amount: Decimal | None
    known_potential_exposure: Decimal
    potential_exposure: Decimal | None
    lines: tuple[LineReconciliation, ...]


def money(value: Decimal) -> Decimal:
    return value.quantize(PAISE, rounding=ROUND_HALF_UP)


def calculate_quantity_exposure(
    *, invoiced_quantity: Decimal, received_quantity: Decimal, unit_price: Decimal
) -> Decimal:
    """Return the exact supported quantity exposure, rounded to paise."""
    if min(invoiced_quantity, received_quantity, unit_price) < 0:
        raise ValueError("Quantities and price must be nonnegative")
    unsupported_quantity = max(invoiced_quantity - received_quantity, Decimal("0"))
    return money(unsupported_quantity * unit_price)


def reconcile_lines(lines: list[LineEvidence]) -> ReconciliationResult:
    if not lines:
        raise ValueError("At least one invoice line is required")

    reconciled = tuple(_reconcile_line(line) for line in lines)
    invoice_currencies = {line.invoice_currency for line in lines}
    has_currency_mismatch = any("currency_mismatch" in line.unknown_fields for line in reconciled)
    currency = next(iter(invoice_currencies)) if len(invoice_currencies) == 1 else None
    if has_currency_mismatch:
        currency = None

    is_complete = currency is not None and all(line.status == "VERIFIED" for line in reconciled)
    invoiced_amount = money(sum((line.invoiced_amount for line in reconciled), Decimal("0")))
    known_exposure = money(
        sum(
            (line.potential_exposure for line in reconciled if line.potential_exposure is not None),
            Decimal("0"),
        )
    )
    expected = None
    potential = None
    if is_complete:
        expected = money(
            sum(
                (line.expected_payable_amount or Decimal("0") for line in reconciled),
                Decimal("0"),
            )
        )
        potential = money(invoiced_amount - expected)
        potential = max(potential, Decimal("0.00"))

    return ReconciliationResult(
        currency=currency,
        is_complete=is_complete,
        invoiced_amount=invoiced_amount,
        expected_payable_amount=expected,
        known_potential_exposure=known_exposure,
        potential_exposure=potential,
        lines=reconciled,
    )


def _reconcile_line(line: LineEvidence) -> LineReconciliation:
    numeric_values = [line.invoiced_quantity, line.invoiced_unit_price, line.line_amount]
    numeric_values.extend(
        value
        for value in (
            line.ordered_quantity,
            line.received_quantity,
            line.agreed_unit_price,
        )
        if value is not None
    )
    if min(numeric_values) < 0:
        raise ValueError("Quantities, prices, and amounts must be nonnegative")

    unknowns: list[str] = []
    if line.purchase_order_item_id is None or line.ordered_quantity is None:
        unknowns.append("ordered_quantity")
    if line.received_quantity is None:
        unknowns.append("received_quantity")
    if line.agreed_unit_price is None:
        unknowns.append("agreed_unit_price")
    if (
        line.purchase_order_currency is None
        or line.invoice_currency != line.purchase_order_currency
    ):
        unknowns.append("currency_mismatch")
    calculated_line_amount = money(line.invoiced_quantity * line.invoiced_unit_price)
    if calculated_line_amount != money(line.line_amount):
        unknowns.append("line_amount")

    supported_quantity = None
    quantity_difference = None
    unit_price_difference = None
    expected_payable = None
    quantity_exposure = None
    price_exposure = None
    potential_exposure = None
    if not unknowns:
        assert line.ordered_quantity is not None
        assert line.received_quantity is not None
        assert line.agreed_unit_price is not None
        supported_quantity = min(
            line.invoiced_quantity,
            line.ordered_quantity,
            line.received_quantity,
        )
        quantity_difference = line.invoiced_quantity - line.received_quantity
        unit_price_difference = line.invoiced_unit_price - line.agreed_unit_price
        expected_payable = money(supported_quantity * line.agreed_unit_price)
        quantity_exposure = money(
            max(line.invoiced_quantity - supported_quantity, Decimal("0"))
            * line.invoiced_unit_price
        )
        price_exposure = money(supported_quantity * max(unit_price_difference, Decimal("0")))
        potential_exposure = money(line.line_amount - expected_payable)
        potential_exposure = max(potential_exposure, Decimal("0.00"))

    return LineReconciliation(
        invoice_item_id=line.invoice_item_id,
        purchase_order_item_id=line.purchase_order_item_id,
        status="INSUFFICIENT_EVIDENCE" if unknowns else "VERIFIED",
        ordered_quantity=line.ordered_quantity,
        invoiced_quantity=line.invoiced_quantity,
        received_quantity=line.received_quantity,
        supported_quantity=supported_quantity,
        agreed_unit_price=line.agreed_unit_price,
        invoiced_unit_price=line.invoiced_unit_price,
        quantity_difference=quantity_difference,
        unit_price_difference=unit_price_difference,
        expected_payable_amount=expected_payable,
        invoiced_amount=money(line.line_amount),
        quantity_exposure=quantity_exposure,
        price_exposure=price_exposure,
        potential_exposure=potential_exposure,
        unknown_fields=tuple(unknowns),
    )
