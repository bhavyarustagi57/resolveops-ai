from copy import deepcopy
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
from app.agent.runtime import build_finalization_context, derive_material_finding_requirements
from app.tools.context import ToolContext
from app.tools.schemas import EvidenceRecordType, EvidenceReference


def _reference() -> EvidenceReference:
    return EvidenceReference(
        record_type=EvidenceRecordType.INVOICE,
        record_id=uuid4(),
        field_path="total_amount",
        case_evidence_version=1,
    )


def _history_item(tool: str, status: str, data: dict, reference: EvidenceReference) -> dict:
    return {
        "tool": tool,
        "result": {
            "status": status,
            "data": data,
            "evidence_refs": [reference.model_dump(mode="json")],
            "error": None,
        },
    }


def _reconciliation(
    reference: EvidenceReference,
    *,
    status: str = "SUCCESS",
    quantity_exposure: str | None = "0.00",
    price_exposure: str | None = "0.00",
    unknown_fields: list[str] | None = None,
) -> dict:
    return _history_item(
        "reconcile_invoice",
        status,
        {
            "currency": "INR" if status == "SUCCESS" else None,
            "is_complete": status == "SUCCESS",
            "potential_exposure": (
                str(float(quantity_exposure or 0) + float(price_exposure or 0))
                if status == "SUCCESS"
                else None
            ),
            "lines": [
                {
                    "quantity_exposure": quantity_exposure,
                    "price_exposure": price_exposure,
                    "unknown_fields": unknown_fields or [],
                }
            ],
            "unknown_fields": [],
        },
        reference,
    )


def _finding(category: str, reference: EvidenceReference) -> EvidenceBackedFinding:
    return EvidenceBackedFinding(
        category=category,
        severity=Severity.HIGH,
        summary=f"Deterministic evidence supports {category.lower()}.",
        evidence_refs=[reference],
        financial_exposure=None,
        currency=None,
    )


def _output(
    findings: list[EvidenceBackedFinding],
    *,
    missing_information: list[str] | None = None,
    limitations: list[str] | None = None,
) -> InvestigationOutput:
    return InvestigationOutput(
        status=InvestigationStatus.INSUFFICIENT_EVIDENCE,
        summary="Deterministic evidence was reviewed.",
        discrepancy_categories=[finding.category for finding in findings],
        findings=findings,
        financial_exposure=None,
        currency=None,
        missing_information=missing_information or [],
        policy_references=[],
        recommended_action=ActionCategory.NO_ACTION,
        human_approval_required=False,
        limitations=limitations or [],
    )


def _validate(
    output: InvestigationOutput,
    reference: EvidenceReference,
    history: list[dict],
) -> None:
    validate_output_evidence(
        output,
        [reference],
        reconciliation=None,
        material_requirements=derive_material_finding_requirements(history),
    )


def test_missing_receipt_finding_omission_is_rejected() -> None:
    reference = _reference()
    history = [
        _history_item("get_goods_receipts", "INSUFFICIENT_EVIDENCE", None, reference),
        _reconciliation(
            reference,
            status="INSUFFICIENT_EVIDENCE",
            quantity_exposure=None,
            price_exposure=None,
            unknown_fields=["received_quantity"],
        ),
    ]

    with pytest.raises(ValueError, match="MISSING_RECEIPT"):
        output = _output([_finding("BANK_FINGERPRINT_VERIFICATION", reference)])
        _validate(output, reference, history)


def test_missing_receipt_finding_with_limitation_and_unknown_exposure_is_accepted() -> None:
    reference = _reference()
    history = [
        _history_item("get_goods_receipts", "INSUFFICIENT_EVIDENCE", None, reference),
        _reconciliation(
            reference,
            status="INSUFFICIENT_EVIDENCE",
            quantity_exposure=None,
            price_exposure=None,
            unknown_fields=["received_quantity"],
        ),
    ]
    output = _output(
        [_finding("MISSING_GOODS_RECEIPT", reference)],
        missing_information=["Goods receipt evidence is missing."],
        limitations=["Financial exposure is unknown without receipt evidence."],
    )

    _validate(output, reference, history)

    assert output.findings[0].financial_exposure is None
    assert output.financial_exposure is None


@pytest.mark.parametrize(
    ("quantity", "price", "missing_category"),
    [("125.00", "0.00", "QUANTITY_DISCREPANCY"), ("0.00", "75.00", "PRICE_DISCREPANCY")],
)
def test_material_quantity_or_price_finding_omission_is_rejected(
    quantity: str, price: str, missing_category: str
) -> None:
    reference = _reference()
    history = [_reconciliation(reference, quantity_exposure=quantity, price_exposure=price)]

    with pytest.raises(ValueError, match=missing_category):
        _validate(_output([]), reference, history)


def test_strong_paid_duplicate_risk_omission_is_rejected() -> None:
    reference = _reference()
    history = [
        _history_item(
            "check_duplicate_payment",
            "SUCCESS",
            {"candidates": [{"classification": "STRONG_DUPLICATE_PAID"}]},
            reference,
        )
    ]

    with pytest.raises(ValueError, match="STRONG_DUPLICATE_PAYMENT"):
        _validate(_output([]), reference, history)


def test_combined_quantity_and_price_discrepancies_require_both_findings() -> None:
    reference = _reference()
    history = [_reconciliation(reference, quantity_exposure="125.00", price_exposure="75.00")]

    with pytest.raises(ValueError, match="PRICE_DISCREPANCY"):
        _validate(_output([_finding("QUANTITY_DISCREPANCY", reference)]), reference, history)


def test_confirmed_bank_mismatch_finding_omission_is_rejected() -> None:
    reference = _reference()
    history = [
        _history_item(
            "compare_supplier_bank",
            "SUCCESS",
            {"comparison_status": "MISMATCH"},
            reference,
        )
    ]

    with pytest.raises(ValueError, match="SUPPLIER_BANK_MISMATCH"):
        _validate(_output([]), reference, history)


def test_inconclusive_bank_check_does_not_require_a_mismatch_finding() -> None:
    reference = _reference()
    history = [
        _history_item(
            "compare_supplier_bank",
            "INSUFFICIENT_EVIDENCE",
            {"comparison_status": "MASKED_MATCH_INCONCLUSIVE"},
            reference,
        )
    ]

    _validate(_output([]), reference, history)


def test_clean_reconciliation_requires_no_material_findings_and_rejects_fabrication() -> None:
    reference = _reference()
    history = [_reconciliation(reference)]
    requirements = derive_material_finding_requirements(history)

    _validate(_output([]), reference, history)
    with pytest.raises(ValueError, match="unsupported material finding"):
        _validate(_output([_finding("QUANTITY_DISCREPANCY", reference)]), reference, history)

    assert requirements == []


def test_compact_context_declares_mandatory_material_findings() -> None:
    reference = _reference()
    history = [
        _history_item("get_goods_receipts", "INSUFFICIENT_EVIDENCE", None, reference),
        _reconciliation(
            reference,
            status="INSUFFICIENT_EVIDENCE",
            quantity_exposure=None,
            price_exposure=None,
            unknown_fields=["received_quantity"],
        ),
    ]
    state = {
        "context": ToolContext(session_id=uuid4(), case_id=uuid4()),
        "evidence_refs": [reference],
        "reconciliation": None,
        "supported_actions": [ActionCategory.NO_ACTION, ActionCategory.REQUEST_RECEIPT_EVIDENCE],
        "tool_history": deepcopy(history),
    }

    compact = build_finalization_context(state)

    assert compact["mandatoryMaterialFindings"] == [
        {
            "type": "MISSING_RECEIPT",
            "acceptedCategories": [
                "INSUFFICIENT_RECONCILIATION_EVIDENCE",
                "MISSING_GOODS_RECEIPT",
                "MISSING_RECEIPT",
            ],
            "requiresMissingInformationOrLimitation": True,
            "financialExposureMustRemainUnknown": True,
            "requiredFindingFields": {
                "financial_exposure": None,
                "currency": None,
            },
            "evidenceRefs": [reference.model_dump(mode="json")],
        }
    ]
    assert compact["reconciliation"]["potential_exposure"] is None


def test_bank_mismatch_context_requires_null_finding_exposure_and_currency() -> None:
    reference = _reference()
    history = [
        _history_item(
            "compare_supplier_bank",
            "SUCCESS",
            {"comparison_status": "MISMATCH"},
            reference,
        )
    ]
    state = {
        "context": ToolContext(session_id=uuid4(), case_id=uuid4()),
        "evidence_refs": [reference],
        "reconciliation": None,
        "supported_actions": [ActionCategory.NO_ACTION, ActionCategory.CREATE_REVIEW_TASK],
        "tool_history": deepcopy(history),
    }

    compact = build_finalization_context(state)

    requirement = compact["mandatoryMaterialFindings"][0]
    assert requirement["type"] == "SUPPLIER_BANK_MISMATCH"
    assert requirement["financialExposureMustRemainUnknown"] is True
    assert requirement["requiredFindingFields"] == {
        "financial_exposure": None,
        "currency": None,
    }
    assert compact["typedFinancialClaims"]["unquantifiedFindingRequirements"] == [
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
    ]
