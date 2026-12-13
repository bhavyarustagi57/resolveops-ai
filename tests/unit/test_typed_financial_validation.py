from decimal import Decimal
from uuid import uuid4

import pytest
from app.agent.contracts import (
    ActionCategory,
    EvidenceBackedFinding,
    InvestigationOutput,
    InvestigationStatus,
    Severity,
    validate_output_evidence,
)
from app.agent.runtime import (
    build_finalization_context,
    derive_material_finding_requirements,
    derive_typed_financial_claims,
)
from app.tools.context import ToolContext
from app.tools.schemas import EvidenceRecordType, EvidenceReference


def _reference() -> EvidenceReference:
    return EvidenceReference(
        record_type=EvidenceRecordType.INVOICE_ITEM,
        record_id=uuid4(),
        field_path="quantities_and_price",
        case_evidence_version=1,
    )


def _reconciliation(
    reference: EvidenceReference,
    lines: list[tuple[str | None, str | None]],
    *,
    status: str = "SUCCESS",
    currency: str | None = "INR",
    unknown_fields: list[str] | None = None,
) -> dict:
    quantity = sum((Decimal(item[0] or "0") for item in lines), Decimal("0"))
    price = sum((Decimal(item[1] or "0") for item in lines), Decimal("0"))
    total = quantity + price if status == "SUCCESS" else None
    return {
        "tool": "reconcile_invoice",
        "result": {
            "status": status,
            "data": {
                "currency": currency if status == "SUCCESS" else None,
                "is_complete": status == "SUCCESS",
                "potential_exposure": f"{total:.2f}" if total is not None else None,
                "lines": [
                    {
                        "quantity_exposure": quantity_value,
                        "price_exposure": price_value,
                        "potential_exposure": (
                            f"{Decimal(quantity_value or '0') + Decimal(price_value or '0'):.2f}"
                            if status == "SUCCESS"
                            else None
                        ),
                        "unknown_fields": unknown_fields or [],
                    }
                    for quantity_value, price_value in lines
                ],
                "unknown_fields": [],
            },
            "evidence_refs": [reference.model_dump(mode="json")],
            "error": None,
        },
    }


def _duplicate(reference: EvidenceReference, amount: str = "120000.00") -> dict:
    return {
        "tool": "check_duplicate_payment",
        "result": {
            "status": "SUCCESS",
            "data": {
                "candidates": [
                    {
                        "classification": "STRONG_DUPLICATE_PAID",
                        "payment_amount": amount,
                        "currency": "INR",
                    }
                ]
            },
            "evidence_refs": [reference.model_dump(mode="json")],
            "error": None,
        },
    }


def _bank_mismatch(reference: EvidenceReference) -> dict:
    return {
        "tool": "compare_supplier_bank",
        "result": {
            "status": "SUCCESS",
            "data": {"comparison_status": "MISMATCH"},
            "evidence_refs": [reference.model_dump(mode="json")],
            "error": None,
        },
    }


def _finding(
    category: str,
    reference: EvidenceReference,
    amount: str | None,
    currency: str | None = "INR",
) -> EvidenceBackedFinding:
    return EvidenceBackedFinding(
        category=category,
        severity=Severity.HIGH,
        summary=f"Deterministic evidence supports {category.lower()}.",
        evidence_refs=[reference],
        financial_exposure=Decimal(amount) if amount is not None else None,
        currency=currency if amount is not None else None,
    )


def _output(
    findings: list[EvidenceBackedFinding],
    overall: str | None,
    *,
    missing_information: list[str] | None = None,
) -> InvestigationOutput:
    return InvestigationOutput(
        status=(
            InvestigationStatus.INSUFFICIENT_EVIDENCE
            if missing_information
            else InvestigationStatus.COMPLETED
        ),
        summary="Deterministic financial evidence was reviewed.",
        discrepancy_categories=[finding.category for finding in findings],
        findings=findings,
        financial_exposure=Decimal(overall) if overall is not None else None,
        currency="INR" if overall is not None else None,
        missing_information=missing_information or [],
        policy_references=[],
        recommended_action=ActionCategory.NO_ACTION,
        human_approval_required=False,
        limitations=[],
    )


def _validate(
    output: InvestigationOutput,
    reference: EvidenceReference,
    history: list[dict],
) -> None:
    validate_output_evidence(
        output,
        [reference],
        typed_financial_claims=derive_typed_financial_claims(history),
        material_requirements=derive_material_finding_requirements(history),
    )


def test_quantity_only_discrepancy_uses_exact_component_and_total() -> None:
    reference = _reference()
    history = [_reconciliation(reference, [("60800.00", "0.00")])]

    _validate(
        _output([_finding("QUANTITY_DISCREPANCY", reference, "60800.00")], "60800.00"),
        reference,
        history,
    )


def test_price_only_discrepancy_uses_exact_component_and_total() -> None:
    reference = _reference()
    history = [_reconciliation(reference, [("0.00", "25200.00")])]

    _validate(
        _output([_finding("PRICE_DISCREPANCY", reference, "25200.00")], "25200.00"),
        reference,
        history,
    )


def test_ro07_combined_components_equal_exact_overall_exposure() -> None:
    reference = _reference()
    history = [_reconciliation(reference, [("60800.00", "25200.00")])]
    output = _output(
        [
            _finding("QUANTITY_DISCREPANCY", reference, "60800.00"),
            _finding("PRICE_DISCREPANCY", reference, "25200.00"),
        ],
        "86000.00",
    )

    _validate(output, reference, history)

    claims = {claim.kind: claim.amount for claim in derive_typed_financial_claims(history)}
    assert claims == {
        "RECONCILIATION_TOTAL": Decimal("86000.00"),
        "QUANTITY_DISCREPANCY": Decimal("60800.00"),
        "PRICE_DISCREPANCY": Decimal("25200.00"),
    }


def test_combined_total_cannot_be_assigned_to_a_component_finding() -> None:
    reference = _reference()
    history = [_reconciliation(reference, [("60800.00", "25200.00")])]
    output = _output(
        [
            _finding("QUANTITY_DISCREPANCY", reference, "86000.00"),
            _finding("PRICE_DISCREPANCY", reference, "25200.00"),
        ],
        "86000.00",
    )

    with pytest.raises(ValueError, match="typed financial claim"):
        _validate(output, reference, history)


def test_duplicate_component_findings_cannot_double_count_the_same_claim() -> None:
    reference = _reference()
    history = [_reconciliation(reference, [("60800.00", "0.00")])]
    output = _output(
        [
            _finding("QUANTITY_DISCREPANCY", reference, "60800.00"),
            _finding("QUANTITY_VARIANCE", reference, "60800.00"),
        ],
        "60800.00",
    )

    with pytest.raises(ValueError, match="duplicate typed financial claim"):
        _validate(output, reference, history)


def test_multi_line_reconciliation_aggregates_components_exactly() -> None:
    reference = _reference()
    history = [_reconciliation(reference, [("40000.00", "10000.00"), ("20800.00", "15200.00")])]
    output = _output(
        [
            _finding("QUANTITY_DISCREPANCY", reference, "60800.00"),
            _finding("PRICE_DISCREPANCY", reference, "25200.00"),
        ],
        "86000.00",
    )

    _validate(output, reference, history)


def test_missing_evidence_preserves_unknown_exposure() -> None:
    reference = _reference()
    history = [
        _reconciliation(
            reference,
            [(None, None)],
            status="INSUFFICIENT_EVIDENCE",
            currency=None,
            unknown_fields=["received_quantity"],
        )
    ]
    output = _output(
        [_finding("MISSING_GOODS_RECEIPT", reference, None)],
        None,
        missing_information=["Goods receipt evidence is missing."],
    )

    _validate(output, reference, history)


def test_duplicate_payment_retains_exact_supported_exposure() -> None:
    reference = _reference()
    history = [_duplicate(reference)]
    output = _output(
        [_finding("DUPLICATE_PAYMENT", reference, "120000.00")],
        "120000.00",
    )

    _validate(output, reference, history)


def test_clean_reconciliation_requires_zero_total_without_material_findings() -> None:
    reference = _reference()
    history = [_reconciliation(reference, [("0.00", "0.00")])]

    _validate(_output([], "0.00"), reference, history)


def test_bank_mismatch_is_unquantified_even_with_clean_reconciliation() -> None:
    reference = _reference()
    history = [
        _reconciliation(reference, [("0.00", "0.00")]),
        _bank_mismatch(reference),
    ]
    valid = _output([_finding("SUPPLIER_BANK_MISMATCH", reference, None)], "0.00")
    fabricated = _output(
        [_finding("SUPPLIER_BANK_MISMATCH", reference, "50000.00")],
        "0.00",
    )

    _validate(valid, reference, history)
    with pytest.raises(ValueError, match="unquantified"):
        _validate(fabricated, reference, history)


def test_compact_context_states_component_and_overall_financial_rules() -> None:
    reference = _reference()
    history = [_reconciliation(reference, [("60800.00", "25200.00")])]
    state = {
        "context": ToolContext(session_id=uuid4(), case_id=uuid4()),
        "evidence_refs": [reference],
        "reconciliation": history[0]["result"]["data"],
        "supported_actions": [ActionCategory.NO_ACTION, ActionCategory.HOLD_INVOICE],
        "tool_history": history,
    }

    context = build_finalization_context(state)

    assert context["typedFinancialClaims"] == {
        "overallExposure": {"amount": "86000.00", "currency": "INR"},
        "findingClaims": [
            {
                "type": "QUANTITY_DISCREPANCY",
                "amount": "60800.00",
                "currency": "INR",
                "acceptedCategories": [
                    "QUANTITY_DISCREPANCY",
                    "QUANTITY_MISMATCH",
                    "QUANTITY_VARIANCE",
                ],
            },
            {
                "type": "PRICE_DISCREPANCY",
                "amount": "25200.00",
                "currency": "INR",
                "acceptedCategories": [
                    "PRICE_DISCREPANCY",
                    "PRICE_MISMATCH",
                    "PRICE_VARIANCE",
                ],
            },
        ],
        "unquantifiedFindingTypes": [
            "MISSING_RECEIPT",
            "INSUFFICIENT_RECONCILIATION_EVIDENCE",
            "SUPPLIER_BANK_MISMATCH",
        ],
        "unquantifiedFindingRequirements": [
            {
                "type": "MISSING_RECEIPT",
                "financial_exposure": None,
                "currency": None,
            },
            {
                "type": "INSUFFICIENT_RECONCILIATION_EVIDENCE",
                "financial_exposure": None,
                "currency": None,
            },
            {
                "type": "SUPPLIER_BANK_MISMATCH",
                "financial_exposure": None,
                "currency": None,
            },
        ],
        "rules": [
            "Use each finding claim only for its matching finding type.",
            "Use overallExposure only for the investigation-level financial_exposure.",
            "Never assign overallExposure to individual component findings.",
            "Never duplicate or sum the same component claim more than once.",
            (
                "For every unquantified finding type, set that finding's "
                "financial_exposure and currency fields to null."
            ),
        ],
    }
