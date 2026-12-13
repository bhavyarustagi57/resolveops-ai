from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.tools.schemas import EvidenceReference

BoundedText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)
]

MATERIAL_FINDING_CATEGORIES: dict[str, frozenset[str]] = {
    "QUANTITY_DISCREPANCY": frozenset(
        {"QUANTITY_DISCREPANCY", "QUANTITY_MISMATCH", "QUANTITY_VARIANCE"}
    ),
    "PRICE_DISCREPANCY": frozenset({"PRICE_DISCREPANCY", "PRICE_MISMATCH", "PRICE_VARIANCE"}),
    "MISSING_RECEIPT": frozenset(
        {
            "INSUFFICIENT_RECONCILIATION_EVIDENCE",
            "MISSING_GOODS_RECEIPT",
            "MISSING_RECEIPT",
        }
    ),
    "INSUFFICIENT_RECONCILIATION_EVIDENCE": frozenset({"INSUFFICIENT_RECONCILIATION_EVIDENCE"}),
    "STRONG_DUPLICATE_PAYMENT": frozenset(
        {"DUPLICATE_INVOICE", "DUPLICATE_PAYMENT", "DUPLICATE_PAYMENT_RISK"}
    ),
    "SUPPLIER_BANK_MISMATCH": frozenset(
        {"BANK_FINGERPRINT_MISMATCH", "BANK_MISMATCH", "SUPPLIER_BANK_MISMATCH"}
    ),
}

UNQUANTIFIED_MATERIAL_FINDING_KINDS = (
    "MISSING_RECEIPT",
    "INSUFFICIENT_RECONCILIATION_EVIDENCE",
    "SUPPLIER_BANK_MISMATCH",
)


@dataclass(frozen=True, slots=True)
class MaterialFindingRequirement:
    kind: str
    accepted_categories: frozenset[str]
    evidence_refs: tuple[EvidenceReference, ...]
    requires_missing_information_or_limitation: bool = False
    financial_exposure_must_remain_unknown: bool = False


@dataclass(frozen=True, slots=True)
class TypedFinancialClaim:
    kind: str
    amount: Decimal
    currency: str
    accepted_categories: frozenset[str] = frozenset()


class AgentModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class InvestigationStatus(StrEnum):
    COMPLETED = "COMPLETED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    FAILED_VALIDATION = "FAILED_VALIDATION"


class Severity(StrEnum):
    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ActionCategory(StrEnum):
    HOLD_INVOICE = "HOLD_INVOICE"
    FLAG_DUPLICATE = "FLAG_DUPLICATE"
    CREATE_REVIEW_TASK = "CREATE_REVIEW_TASK"
    REQUEST_RECEIPT_EVIDENCE = "REQUEST_RECEIPT_EVIDENCE"
    NO_ACTION = "NO_ACTION"


class EvidenceBackedFinding(AgentModel):
    category: Annotated[str, StringConstraints(pattern=r"^[A-Z][A-Z0-9_]{1,49}$")]
    severity: Severity
    summary: BoundedText
    evidence_refs: list[EvidenceReference] = Field(min_length=1, max_length=20)
    financial_exposure: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=2)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")

    @model_validator(mode="after")
    def known_amount_requires_currency(self) -> "EvidenceBackedFinding":
        if self.financial_exposure is not None and self.currency is None:
            raise ValueError("known financial exposure requires currency")
        return self


class InvestigationOutput(AgentModel):
    status: InvestigationStatus
    summary: BoundedText
    discrepancy_categories: list[str] = Field(max_length=12)
    findings: list[EvidenceBackedFinding] = Field(max_length=20)
    financial_exposure: Decimal | None = Field(default=None, ge=0, max_digits=18, decimal_places=2)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    missing_information: list[BoundedText] = Field(max_length=20)
    policy_references: list[EvidenceReference] = Field(max_length=12)
    recommended_action: ActionCategory
    human_approval_required: bool
    limitations: list[BoundedText] = Field(max_length=20)

    @model_validator(mode="after")
    def validate_known_amount_and_action(self) -> "InvestigationOutput":
        if self.financial_exposure is not None and self.currency is None:
            raise ValueError("known financial exposure requires currency")
        consequential = self.recommended_action in {
            ActionCategory.HOLD_INVOICE,
            ActionCategory.FLAG_DUPLICATE,
            ActionCategory.CREATE_REVIEW_TASK,
        }
        if consequential and not self.human_approval_required:
            raise ValueError("consequential proposals require human approval")
        return self


def _reference_key(reference: EvidenceReference) -> tuple[Any, ...]:
    return (
        reference.record_type,
        reference.record_id,
        reference.field_path,
        reference.case_evidence_version,
        reference.policy_version,
    )


def validate_output_evidence(
    output: InvestigationOutput,
    retrieved_references: list[EvidenceReference],
    *,
    reconciliation: dict[str, Any] | None = None,
    typed_financial_claims: list[TypedFinancialClaim] | None = None,
    supported_actions: set[ActionCategory] | None = None,
    material_requirements: list[MaterialFindingRequirement] | None = None,
) -> None:
    """Reject model claims that cannot be resolved to retrieved deterministic evidence."""
    allowed = {_reference_key(reference) for reference in retrieved_references}
    claimed = [
        reference for finding in output.findings for reference in finding.evidence_refs
    ] + output.policy_references
    if any(_reference_key(reference) not in allowed for reference in claimed):
        raise ValueError("output contains an unsupported evidence reference")

    if typed_financial_claims is not None:
        _validate_typed_financial_claims(output, typed_financial_claims)
    if supported_actions is not None and output.recommended_action not in supported_actions:
        raise ValueError("recommended action is not supported by deterministic evidence")
    if material_requirements is not None:
        _validate_material_finding_coverage(output, material_requirements)


def _validate_material_finding_coverage(
    output: InvestigationOutput,
    requirements: list[MaterialFindingRequirement],
) -> None:
    required_categories = {
        category for requirement in requirements for category in requirement.accepted_categories
    }
    all_material_categories = set().union(*MATERIAL_FINDING_CATEGORIES.values())
    for finding in output.findings:
        is_material = finding.category in all_material_categories
        if is_material and finding.category not in required_categories:
            raise ValueError(f"unsupported material finding: {finding.category}")

    for requirement in requirements:
        matches = [
            finding
            for finding in output.findings
            if finding.category in requirement.accepted_categories
        ]
        if not matches:
            raise ValueError(f"required material finding missing: {requirement.kind}")
        relevant = {_reference_key(reference) for reference in requirement.evidence_refs}
        if relevant and not any(
            _reference_key(reference) in relevant
            for finding in matches
            for reference in finding.evidence_refs
        ):
            raise ValueError(f"material finding lacks relevant evidence: {requirement.kind}")
        if requirement.financial_exposure_must_remain_unknown and any(
            finding.financial_exposure is not None for finding in matches
        ):
            raise ValueError(f"material finding exposure must remain unknown: {requirement.kind}")
        if requirement.requires_missing_information_or_limitation:
            limitations = " ".join([*output.missing_information, *output.limitations]).lower()
            if not any(term in limitations for term in {"evidence", "receipt", "reconciliation"}):
                raise ValueError(f"missing information or limitation required: {requirement.kind}")


def _validate_typed_financial_claims(
    output: InvestigationOutput,
    claims: list[TypedFinancialClaim],
) -> None:
    category_kinds = {
        category: kind
        for kind, categories in MATERIAL_FINDING_CATEGORIES.items()
        for category in categories
    }
    claims_by_kind: dict[str, list[TypedFinancialClaim]] = {}
    for claim in claims:
        claims_by_kind.setdefault(claim.kind, []).append(claim)

    used: set[tuple[str, Decimal, str]] = set()
    quantified_findings: list[tuple[str, Decimal, str]] = []
    unquantified = set(UNQUANTIFIED_MATERIAL_FINDING_KINDS)
    for finding in output.findings:
        kind = category_kinds.get(finding.category)
        if finding.financial_exposure is None:
            if kind in {
                "QUANTITY_DISCREPANCY",
                "PRICE_DISCREPANCY",
                "STRONG_DUPLICATE_PAYMENT",
            } and claims_by_kind.get(kind):
                raise ValueError(f"typed financial claim is required: {kind}")
            continue
        if kind in unquantified:
            raise ValueError(f"unquantified finding cannot claim financial exposure: {kind}")
        if kind is None:
            raise ValueError("finding financial exposure has no deterministic claim type")
        matching = [
            claim
            for claim in claims_by_kind.get(kind, [])
            if claim.amount == finding.financial_exposure and claim.currency == finding.currency
        ]
        if not matching:
            raise ValueError(f"financial exposure conflicts with typed financial claim: {kind}")
        key = (kind, finding.financial_exposure, str(finding.currency))
        if key in used:
            raise ValueError(f"duplicate typed financial claim: {kind}")
        used.add(key)
        quantified_findings.append(key)

    reconciliation_totals = claims_by_kind.get("RECONCILIATION_TOTAL", [])
    if reconciliation_totals:
        total = reconciliation_totals[0]
        if output.financial_exposure != total.amount or output.currency != total.currency:
            raise ValueError("overall financial exposure conflicts with reconciliation total")
        return

    unique_finding_amounts = {(amount, currency) for _, amount, currency in quantified_findings}
    if len(unique_finding_amounts) == 1:
        amount, currency = next(iter(unique_finding_amounts))
        if output.financial_exposure != amount or output.currency != currency:
            raise ValueError("overall financial exposure conflicts with typed finding claim")
    elif output.financial_exposure is not None:
        raise ValueError("overall financial exposure has no deterministic aggregate claim")
