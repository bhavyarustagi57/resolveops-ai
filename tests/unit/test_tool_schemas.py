from uuid import uuid4

import pytest
from app.tools.schemas import (
    EmptyToolInput,
    EvidenceLookupInput,
    EvidenceRecordType,
    PolicySearchInput,
)
from pydantic import ValidationError


def test_empty_tool_input_rejects_model_controlled_context() -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        EmptyToolInput.model_validate({"session_id": str(uuid4())})


def test_policy_search_input_is_bounded() -> None:
    parsed = PolicySearchInput.model_validate({"query": "  receipt evidence  ", "limit": 3})

    assert parsed.query == "receipt evidence"
    assert parsed.limit == 3
    with pytest.raises(ValidationError):
        PolicySearchInput.model_validate({"query": "x" * 121, "limit": 4})


def test_evidence_lookup_uses_an_allowlisted_record_type_and_uuid() -> None:
    record_id = uuid4()
    parsed = EvidenceLookupInput.model_validate(
        {"record_type": "invoice", "record_id": str(record_id)}
    )

    assert parsed.record_type is EvidenceRecordType.INVOICE
    assert parsed.record_id == record_id
    with pytest.raises(ValidationError):
        EvidenceLookupInput.model_validate(
            {"record_type": "database_table", "record_id": str(record_id)}
        )


def test_tool_input_schema_is_machine_readable_and_closed() -> None:
    schema = PolicySearchInput.model_json_schema(mode="validation")

    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert schema["properties"]["query"]["maxLength"] == 120
