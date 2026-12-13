import json

from pydantic import ValidationError

from app.agent.contracts import MATERIAL_FINDING_CATEGORIES

_SAFE_SCHEMA_FIELDS = frozenset(
    {
        "status",
        "summary",
        "discrepancy_categories",
        "findings",
        "category",
        "severity",
        "evidence_refs",
        "financial_exposure",
        "currency",
        "missing_information",
        "policy_references",
        "recommended_action",
        "human_approval_required",
        "limitations",
        "record_type",
        "record_id",
        "field_path",
        "case_evidence_version",
        "policy_version",
    }
)
_SAFE_SCHEMA_ERROR_TYPES = frozenset(
    {
        "decimal_max_digits",
        "decimal_max_places",
        "enum",
        "extra_forbidden",
        "greater_than_equal",
        "int_parsing",
        "json_invalid",
        "list_type",
        "missing",
        "string_pattern_mismatch",
        "string_too_long",
        "string_too_short",
        "string_type",
        "too_long",
        "too_short",
        "value_error",
    }
)
_SAFE_STATIC_REJECTIONS = frozenset(
    {
        "known financial exposure requires currency",
        "consequential proposals require human approval",
        "output contains an unsupported evidence reference",
        "recommended action is not supported by deterministic evidence",
        "finding financial exposure has no deterministic claim type",
        "overall financial exposure conflicts with reconciliation total",
        "overall financial exposure conflicts with typed finding claim",
        "overall financial exposure has no deterministic aggregate claim",
        "deterministic reconciliation components conflict with total",
        "model returned neither tools nor final output",
        "authoritative output was not schema constrained",
        "structured output was truncated",
    }
)
_SAFE_KIND_REJECTION_PREFIXES = (
    "required material finding missing: ",
    "material finding lacks relevant evidence: ",
    "material finding exposure must remain unknown: ",
    "missing information or limitation required: ",
    "typed financial claim is required: ",
    "unquantified finding cannot claim financial exposure: ",
    "financial exposure conflicts with typed financial claim: ",
    "duplicate typed financial claim: ",
)


def _allowlisted_rejection_detail(detail: str) -> str | None:
    if detail in _SAFE_STATIC_REJECTIONS:
        return detail
    for prefix in _SAFE_KIND_REJECTION_PREFIXES:
        if detail.startswith(prefix) and detail.removeprefix(prefix) in MATERIAL_FINDING_CATEGORIES:
            return detail
    if detail.startswith("unsupported material finding: "):
        return "unsupported material finding category"
    return None


def sanitized_validation_failure(
    exc: ValidationError | ValueError | json.JSONDecodeError,
) -> tuple[str, list[dict[str, str]]]:
    if isinstance(exc, ValidationError):
        details: list[dict[str, str]] = []
        for error in exc.errors(include_input=False)[:20]:
            location = ".".join(
                str(part) if isinstance(part, int) or part in _SAFE_SCHEMA_FIELDS else "field"
                for part in error["loc"]
            )
            error_type = str(error["type"])
            detail = {
                "location": location or "output",
                "type": (
                    error_type
                    if error_type in _SAFE_SCHEMA_ERROR_TYPES
                    else "schema_validation_failed"
                ),
            }
            contextual = _allowlisted_rejection_detail(str(error.get("ctx", {}).get("error", "")))
            if contextual:
                detail["reason"] = contextual
            details.append(detail)
        return "ValidationError", details
    if isinstance(exc, json.JSONDecodeError):
        return "JSONDecodeError", [{"type": "invalid JSON structure"}]
    detail = _allowlisted_rejection_detail(str(exc))
    return "ValueError", [{"type": detail or "deterministic validation rule rejected the output"}]


def bounded_repair_instruction(
    category: str,
    details: list[dict[str, str]],
    active_material_categories: list[str],
) -> str:
    rejection = json.dumps(
        {
            "category": category,
            "details": details,
            "materialCategoryContract": {
                "activeMaterialFindingCategories": active_material_categories,
                "emptyListProhibitsMaterialFindings": True,
            },
        },
        separators=(",", ":"),
        sort_keys=True,
    )
    return (
        "The previous schema-constrained response failed local validation. "
        f"Sanitized rejection: {rejection}. Correct every listed issue and return one "
        "JSON object using only the supplied compact context and allowed enum values. "
        "Do not invent missing evidence."
    )
