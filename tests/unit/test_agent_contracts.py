from decimal import Decimal
from uuid import uuid4

import pytest
from app.agent.contracts import (
    ActionCategory,
    EvidenceBackedFinding,
    InvestigationOutput,
    InvestigationStatus,
    Severity,
    TypedFinancialClaim,
    validate_output_evidence,
)
from app.agent.provider import gemini_response_schema
from app.agent.redaction import redact_sensitive
from app.tools.schemas import EvidenceRecordType, EvidenceReference


def _reference() -> EvidenceReference:
    return EvidenceReference(
        record_type=EvidenceRecordType.INVOICE,
        record_id=uuid4(),
        field_path="total_amount",
        case_evidence_version=1,
    )


def test_unknown_exposure_stays_unknown_and_requires_no_financial_amount() -> None:
    reference = _reference()
    output = InvestigationOutput(
        status=InvestigationStatus.INSUFFICIENT_EVIDENCE,
        summary="Receipt evidence is missing.",
        discrepancy_categories=["MISSING_RECEIPT"],
        findings=[
            EvidenceBackedFinding(
                category="MISSING_RECEIPT",
                severity=Severity.MEDIUM,
                summary="No receipt record was returned.",
                evidence_refs=[reference],
                financial_exposure=None,
                currency="INR",
            )
        ],
        financial_exposure=None,
        currency="INR",
        missing_information=["Goods receipt"],
        policy_references=[],
        recommended_action=ActionCategory.REQUEST_RECEIPT_EVIDENCE,
        human_approval_required=False,
        limitations=["Exposure cannot be calculated without receipt evidence."],
    )

    validate_output_evidence(output, [reference], reconciliation=None)
    assert output.financial_exposure is None
    assert output.currency == "INR"


def test_invented_evidence_and_unsupported_amount_are_rejected() -> None:
    retrieved = _reference()
    invented = retrieved.model_copy(update={"record_id": uuid4()})
    output = InvestigationOutput(
        status=InvestigationStatus.COMPLETED,
        summary="Unsupported result.",
        discrepancy_categories=["QUANTITY_VARIANCE"],
        findings=[
            EvidenceBackedFinding(
                category="QUANTITY_VARIANCE",
                severity=Severity.HIGH,
                summary="An unsupported amount was supplied.",
                evidence_refs=[invented],
                financial_exposure=Decimal("1.00"),
                currency="INR",
            )
        ],
        financial_exposure=Decimal("1.00"),
        currency="INR",
        missing_information=[],
        policy_references=[],
        recommended_action=ActionCategory.HOLD_INVOICE,
        human_approval_required=True,
        limitations=[],
    )

    with pytest.raises(ValueError, match="evidence"):
        validate_output_evidence(
            output,
            [retrieved],
            reconciliation={"potential_exposure": "500000.00", "currency": "INR"},
        )


def test_exact_paid_duplicate_amount_is_a_supported_financial_claim() -> None:
    reference = _reference()
    output = InvestigationOutput(
        status=InvestigationStatus.COMPLETED,
        summary="A matching historical invoice has completed payment evidence.",
        discrepancy_categories=["DUPLICATE_INVOICE"],
        findings=[
            EvidenceBackedFinding(
                category="DUPLICATE_INVOICE",
                severity=Severity.HIGH,
                summary="The deterministic duplicate check found a paid match.",
                evidence_refs=[reference],
                financial_exposure=Decimal("120000.00"),
                currency="INR",
            )
        ],
        financial_exposure=Decimal("120000.00"),
        currency="INR",
        missing_information=[],
        policy_references=[],
        recommended_action=ActionCategory.FLAG_DUPLICATE,
        human_approval_required=True,
        limitations=[],
    )

    validate_output_evidence(
        output,
        [reference],
        typed_financial_claims=[
            TypedFinancialClaim(
                kind="STRONG_DUPLICATE_PAYMENT",
                amount=Decimal("120000.00"),
                currency="INR",
                accepted_categories=frozenset({"DUPLICATE_INVOICE"}),
            )
        ],
        supported_actions={ActionCategory.FLAG_DUPLICATE, ActionCategory.NO_ACTION},
    )


def test_zero_exposure_cannot_support_an_invoice_hold() -> None:
    reference = _reference()
    output = InvestigationOutput(
        status=InvestigationStatus.COMPLETED,
        summary="The records reconcile with no exposure.",
        discrepancy_categories=[],
        findings=[
            EvidenceBackedFinding(
                category="NO_FINANCIAL_DISCREPANCY",
                severity=Severity.INFO,
                summary="Deterministic reconciliation found zero exposure.",
                evidence_refs=[reference],
                financial_exposure=Decimal("0.00"),
                currency="INR",
            )
        ],
        financial_exposure=Decimal("0.00"),
        currency="INR",
        missing_information=[],
        policy_references=[],
        recommended_action=ActionCategory.HOLD_INVOICE,
        human_approval_required=True,
        limitations=[],
    )

    with pytest.raises(ValueError, match="action"):
        validate_output_evidence(
            output,
            [reference],
            reconciliation={"potential_exposure": "0.00", "currency": "INR"},
            supported_actions={ActionCategory.NO_ACTION},
        )


def test_secret_redaction_covers_text_exception_chains_and_nested_events() -> None:
    marker = "synthetic-secret-marker-123"
    error = RuntimeError(f"connection failed password={marker}")
    error.__cause__ = ValueError(f"postgresql://user:{marker}@localhost/db")

    redacted = redact_sensitive(
        {"message": str(error), "exception": error, "nested": [f"token={marker}"]},
        secrets=[marker],
    )

    serialized = str(redacted)
    assert marker not in serialized
    assert "[REDACTED]" in serialized


def test_gemini_response_schema_uses_only_supported_json_schema_keywords() -> None:
    schema = gemini_response_schema()

    def keys(value):
        if isinstance(value, dict):
            return set(value) | set().union(*(keys(item) for item in value.values()))
        if isinstance(value, list):
            return set().union(*(keys(item) for item in value))
        return set()

    all_keys = keys(schema)

    for unsupported in (
        "additionalProperties",
        "default",
        "pattern",
        "minLength",
        "maxLength",
        "$defs",
        "$ref",
        "format",
        "minItems",
        "maxItems",
        "minimum",
        "maximum",
    ):
        assert unsupported not in all_keys
    assert schema["type"] == "object"
    assert "findings" in schema["properties"]
