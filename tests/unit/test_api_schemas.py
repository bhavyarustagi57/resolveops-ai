from uuid import uuid4

import pytest
from app.schemas import FindingResponse
from pydantic import ValidationError


def _finding(reference: dict) -> dict:
    return {
        "id": uuid4(),
        "category": "QUANTITY_DISCREPANCY",
        "severity": "HIGH",
        "summary": "Received quantity is lower than invoiced quantity.",
        "amount": "60800.00",
        "evidence_refs": [reference],
    }


def test_finding_response_serializes_historical_reference_as_camel_case() -> None:
    record_id = uuid4()
    response = FindingResponse.model_validate(
        _finding(
            {
                "record_type": "invoice_item",
                "record_id": record_id,
                "field_path": "quantities_and_price",
                "case_evidence_version": 1,
            }
        )
    )

    assert response.model_dump(mode="json", by_alias=True)["evidenceRefs"] == [
        {
            "recordType": "invoice_item",
            "recordId": str(record_id),
            "fieldPath": "quantities_and_price",
            "caseEvidenceVersion": 1,
            "policyVersion": None,
        }
    ]


def test_finding_response_rejects_malformed_persisted_reference() -> None:
    with pytest.raises(ValidationError):
        FindingResponse.model_validate(
            _finding(
                {
                    "record_type": "invoice_item",
                    "field_path": "quantities_and_price",
                    "case_evidence_version": 1,
                }
            )
        )
