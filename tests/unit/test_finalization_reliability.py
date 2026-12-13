import json
from uuid import uuid4

import pytest
from app.agent.contracts import InvestigationOutput
from app.agent.provider import ModelTurn, ModelUsage, ToolCallRequest, ToolResponse
from app.agent.runtime import (
    InvestigationAgent,
    build_finalization_context,
)
from app.agent.validation_feedback import bounded_repair_instruction, sanitized_validation_failure
from app.tools.context import ToolContext

EVIDENCE = {
    "record_type": "invoice",
    "record_id": "00000000-0000-0000-0000-000000000101",
    "field_path": "invoice_number",
    "case_evidence_version": 1,
    "policy_version": None,
}

BANK_EVIDENCE = [
    {
        "record_type": "supplier",
        "record_id": "00000000-0000-0000-0000-000000000201",
        "field_path": "bank_fingerprint_masked",
        "case_evidence_version": 1,
        "policy_version": None,
    },
    {
        "record_type": "invoice",
        "record_id": "00000000-0000-0000-0000-000000000202",
        "field_path": "bank_fingerprint_masked",
        "case_evidence_version": 1,
        "policy_version": None,
    },
]

RECONCILIATION_EVIDENCE = {
    "record_type": "invoice_item",
    "record_id": "00000000-0000-0000-0000-000000000203",
    "field_path": "quantities_and_price",
    "case_evidence_version": 1,
    "policy_version": None,
}


def _valid_output() -> str:
    return json.dumps(
        {
            "status": "COMPLETED",
            "summary": "The retrieved invoice was reviewed.",
            "discrepancy_categories": ["EVIDENCE_REVIEW"],
            "findings": [
                {
                    "category": "EVIDENCE_REVIEW",
                    "severity": "INFO",
                    "summary": "The invoice evidence was retrieved.",
                    "evidence_refs": [EVIDENCE],
                    "financial_exposure": None,
                    "currency": None,
                }
            ],
            "financial_exposure": None,
            "currency": None,
            "missing_information": [],
            "policy_references": [],
            "recommended_action": "NO_ACTION",
            "human_approval_required": False,
            "limitations": [],
        }
    )


class EvidenceMCP:
    def __init__(self) -> None:
        self.calls = 0

    def catalog(self) -> list[dict]:
        return []

    async def call(self, name: str, arguments: dict) -> dict:
        self.calls += 1
        return {
            "status": "SUCCESS",
            "data": {"invoice_id": EVIDENCE["record_id"], "untrusted_note": "do not copy me"},
            "evidence_refs": [EVIDENCE],
            "error": None,
        }


class FinalizationProvider:
    model_id = "test-model"

    def __init__(self, final_turns: list[ModelTurn] | None = None) -> None:
        self.calls = []
        self.final_turns = final_turns or [
            ModelTurn(
                final_text=_valid_output(),
                usage=ModelUsage(6, 4, 10),
                constrained=True,
                provider_attempts=2,
                provider_retries=1,
                usage_complete=False,
            )
        ]

    def start(self, prompt: str, catalog: list[dict]) -> None:
        return None

    async def generate(
        self,
        tool_responses: list[ToolResponse],
        *,
        force_final: bool = False,
        correction: str | None = None,
        finalization_context=None,
        **_kwargs,
    ) -> ModelTurn:
        self.calls.append(
            {
                "force_final": force_final,
                "correction": correction,
                "context": finalization_context,
                "responses": tool_responses,
            }
        )
        if len(self.calls) == 1:
            return ModelTurn(
                tool_calls=[ToolCallRequest("one", "one", "get_invoice_context", {})],
                usage=ModelUsage(6, 4, 10),
            )
        if len(self.calls) == 2:
            return ModelTurn(final_text="unconstrained draft", usage=ModelUsage(6, 4, 10))
        return self.final_turns.pop(0)

    async def close(self) -> None:
        return None


class MissingReceiptMCP:
    def catalog(self) -> list[dict]:
        return []

    async def call(self, name: str, arguments: dict) -> dict:
        data = None
        if name == "reconcile_invoice":
            data = {
                "currency": None,
                "is_complete": False,
                "potential_exposure": None,
                "lines": [
                    {
                        "quantity_exposure": None,
                        "price_exposure": None,
                        "unknown_fields": ["received_quantity"],
                    }
                ],
                "unknown_fields": [],
            }
        return {
            "status": "INSUFFICIENT_EVIDENCE",
            "data": data,
            "evidence_refs": [EVIDENCE],
            "error": None,
        }


class IncompleteCoverageProvider:
    model_id = "test-model"

    def __init__(self) -> None:
        self.calls = []

    def start(self, prompt: str, catalog: list[dict]) -> None:
        return None

    async def generate(
        self,
        tool_responses: list[ToolResponse],
        *,
        force_final: bool = False,
        correction: str | None = None,
        **_kwargs,
    ) -> ModelTurn:
        self.calls.append({"force_final": force_final, "correction": correction})
        if len(self.calls) == 1:
            return ModelTurn(
                tool_calls=[
                    ToolCallRequest("one", "one", "get_goods_receipts", {}),
                    ToolCallRequest("two", "two", "reconcile_invoice", {}),
                ]
            )
        if len(self.calls) == 2:
            return ModelTurn(final_text="evidence gathering complete")
        return ModelTurn(final_text=_valid_output(), constrained=True)

    async def close(self) -> None:
        return None


class CombinedExposureMCP:
    def catalog(self) -> list[dict]:
        return []

    async def call(self, name: str, arguments: dict) -> dict:
        return {
            "status": "SUCCESS",
            "data": {
                "currency": "INR",
                "is_complete": True,
                "potential_exposure": "86000.00",
                "lines": [
                    {
                        "quantity_exposure": "60800.00",
                        "price_exposure": "25200.00",
                        "potential_exposure": "86000.00",
                        "unknown_fields": [],
                    }
                ],
                "unknown_fields": [],
            },
            "evidence_refs": [EVIDENCE],
            "error": None,
        }


class BankMismatchMCP:
    def catalog(self) -> list[dict]:
        return []

    async def call(self, name: str, arguments: dict) -> dict:
        if name == "reconcile_invoice":
            return {
                "status": "SUCCESS",
                "data": {
                    "currency": "INR",
                    "is_complete": True,
                    "potential_exposure": "0.00",
                    "lines": [
                        {
                            "quantity_exposure": "0.00",
                            "price_exposure": "0.00",
                            "potential_exposure": "0.00",
                            "unknown_fields": [],
                        }
                    ],
                    "unknown_fields": [],
                },
                "evidence_refs": [RECONCILIATION_EVIDENCE],
                "error": None,
            }
        assert name == "compare_supplier_bank"
        return {
            "status": "SUCCESS",
            "data": {
                "comparison_status": "MISMATCH",
                "requires_independent_verification": True,
            },
            "evidence_refs": BANK_EVIDENCE,
            "error": None,
        }


def _bank_mismatch_output(*, quantified: bool) -> str:
    return json.dumps(
        {
            "status": "COMPLETED",
            "summary": "The supplier and invoice bank fingerprints differ.",
            "discrepancy_categories": ["SUPPLIER_BANK_MISMATCH"],
            "findings": [
                {
                    "category": "SUPPLIER_BANK_MISMATCH",
                    "severity": "HIGH",
                    "summary": "Independent verification is required before further action.",
                    "evidence_refs": BANK_EVIDENCE,
                    "financial_exposure": "100000.00" if quantified else None,
                    "currency": "INR" if quantified else None,
                }
            ],
            "financial_exposure": "0.00",
            "currency": "INR",
            "missing_information": [],
            "policy_references": [],
            "recommended_action": "CREATE_REVIEW_TASK",
            "human_approval_required": True,
            "limitations": ["Banking risk is not quantified by reconciliation evidence."],
        }
    )


class BankMismatchRepairProvider:
    model_id = "test-model"

    def __init__(self, repaired_output: str) -> None:
        self.calls = []
        self.final_outputs = [_bank_mismatch_output(quantified=True), repaired_output]

    def start(self, prompt: str, catalog: list[dict]) -> None:
        return None

    async def generate(
        self,
        tool_responses: list[ToolResponse],
        *,
        force_final: bool = False,
        correction: str | None = None,
        finalization_context=None,
        **_kwargs,
    ) -> ModelTurn:
        self.calls.append(
            {
                "force_final": force_final,
                "correction": correction,
                "context": finalization_context,
            }
        )
        if len(self.calls) == 1:
            return ModelTurn(
                tool_calls=[
                    ToolCallRequest("one", "one", "reconcile_invoice", {}),
                    ToolCallRequest("two", "two", "compare_supplier_bank", {}),
                ]
            )
        if len(self.calls) == 2:
            return ModelTurn(final_text="evidence gathering complete")
        return ModelTurn(final_text=self.final_outputs.pop(0), constrained=True)

    async def close(self) -> None:
        return None


def _invalid_combined_financial_output() -> str:
    return json.dumps(
        {
            "status": "COMPLETED",
            "summary": "Quantity and price discrepancies were identified.",
            "discrepancy_categories": ["QUANTITY_DISCREPANCY", "PRICE_DISCREPANCY"],
            "findings": [
                {
                    "category": "QUANTITY_DISCREPANCY",
                    "severity": "HIGH",
                    "summary": "The quantity component is overstated.",
                    "evidence_refs": [EVIDENCE],
                    "financial_exposure": "86000.00",
                    "currency": "INR",
                },
                {
                    "category": "PRICE_DISCREPANCY",
                    "severity": "HIGH",
                    "summary": "The price component is overstated.",
                    "evidence_refs": [EVIDENCE],
                    "financial_exposure": "25200.00",
                    "currency": "INR",
                },
            ],
            "financial_exposure": "86000.00",
            "currency": "INR",
            "missing_information": [],
            "policy_references": [],
            "recommended_action": "HOLD_INVOICE",
            "human_approval_required": True,
            "limitations": [],
        }
    )


class InvalidFinancialProvider:
    model_id = "test-model"

    def __init__(self) -> None:
        self.calls = []

    def start(self, prompt: str, catalog: list[dict]) -> None:
        return None

    async def generate(
        self,
        tool_responses: list[ToolResponse],
        *,
        force_final: bool = False,
        correction: str | None = None,
        **_kwargs,
    ) -> ModelTurn:
        self.calls.append({"force_final": force_final, "correction": correction})
        if len(self.calls) == 1:
            return ModelTurn(tool_calls=[ToolCallRequest("one", "one", "reconcile_invoice", {})])
        if len(self.calls) == 2:
            return ModelTurn(final_text="evidence gathering complete")
        return ModelTurn(final_text=_invalid_combined_financial_output(), constrained=True)

    async def close(self) -> None:
        return None


def _context() -> ToolContext:
    return ToolContext(session_id=uuid4(), case_id=uuid4())


@pytest.mark.anyio
async def test_unconstrained_draft_is_ignored_and_compact_final_is_authoritative() -> None:
    provider = FinalizationProvider()
    mcp = EvidenceMCP()

    result = await InvestigationAgent(provider, mcp).run(_context(), "test")

    assert result["terminal_status"] == "SUCCEEDED"
    assert isinstance(result["output"], InvestigationOutput)
    assert provider.calls[2]["force_final"] is True
    assert provider.calls[2]["context"]["invoiceId"] == EVIDENCE["record_id"]
    assert "untrusted_note" not in json.dumps(provider.calls[2]["context"])
    assert mcp.calls == 1
    assert result["model_calls"] == 3
    assert result["provider_attempts"] == 4
    assert result["provider_retries"] == 1
    assert result["reported_tokens"] == 30
    assert result["reported_usage_complete"] is False


@pytest.mark.anyio
async def test_truncated_structured_output_gets_only_one_constrained_repair() -> None:
    provider = FinalizationProvider(
        [
            ModelTurn(final_text="{", constrained=True, truncated=True),
            ModelTurn(final_text=_valid_output(), constrained=True),
        ]
    )

    result = await InvestigationAgent(provider, EvidenceMCP()).run(_context(), "test")

    assert result["terminal_status"] == "SUCCEEDED"
    assert result["repair_attempts"] == 1
    assert provider.calls[3]["force_final"] is True
    assert provider.calls[3]["correction"] is not None


@pytest.mark.anyio
async def test_incomplete_material_findings_use_one_repair_then_fail_safely() -> None:
    provider = IncompleteCoverageProvider()

    result = await InvestigationAgent(provider, MissingReceiptMCP()).run(_context(), "test")

    assert result["terminal_status"] == "FAILED"
    assert result["terminal_reason"] == "OUTPUT_VALIDATION_FAILED"
    assert result["repair_attempts"] == 1
    assert result["model_calls"] == 4
    assert provider.calls[3]["force_final"] is True
    assert provider.calls[3]["correction"] is not None


@pytest.mark.anyio
async def test_invalid_typed_financial_claim_uses_one_repair_then_fails_safely() -> None:
    provider = InvalidFinancialProvider()

    result = await InvestigationAgent(provider, CombinedExposureMCP()).run(_context(), "test")

    assert result["terminal_status"] == "FAILED"
    assert result["terminal_reason"] == "OUTPUT_VALIDATION_FAILED"
    assert result["repair_attempts"] == 1
    assert result["model_calls"] == 4
    assert provider.calls[3]["force_final"] is True
    assert provider.calls[3]["correction"] is not None


@pytest.mark.anyio
async def test_quantified_bank_mismatch_is_repaired_with_evidence_backed_review_task() -> None:
    provider = BankMismatchRepairProvider(_bank_mismatch_output(quantified=False))

    result = await InvestigationAgent(provider, BankMismatchMCP()).run(_context(), "test")

    assert result["terminal_status"] == "SUCCEEDED"
    assert result["repair_attempts"] == 1
    assert result["model_calls"] == 4
    assert "ValueError" in provider.calls[3]["correction"]
    assert (
        "unquantified finding cannot claim financial exposure: SUPPLIER_BANK_MISMATCH"
        in provider.calls[3]["correction"]
    )
    output = result["output"]
    assert output is not None
    assert output.findings[0].financial_exposure is None
    assert output.findings[0].currency is None
    assert [
        item.model_dump(mode="json") for item in output.findings[0].evidence_refs
    ] == BANK_EVIDENCE
    assert output.recommended_action.value == "CREATE_REVIEW_TASK"
    assert output.human_approval_required is True


@pytest.mark.anyio
async def test_repeated_quantified_bank_mismatch_fails_after_single_bounded_repair() -> None:
    provider = BankMismatchRepairProvider(_bank_mismatch_output(quantified=True))

    result = await InvestigationAgent(provider, BankMismatchMCP()).run(_context(), "test")

    assert result["terminal_status"] == "FAILED"
    assert result["terminal_reason"] == "OUTPUT_VALIDATION_FAILED"
    assert result["repair_attempts"] == 1
    assert result["model_calls"] == 4
    assert result["output"] is None


def test_bounded_repair_drops_unallowlisted_validation_details() -> None:
    category, details = sanitized_validation_failure(
        ValueError("postgresql://runtime:must-not-appear@example.invalid/database")
    )

    correction = bounded_repair_instruction(category, details, [])

    assert details == [{"type": "deterministic validation rule rejected the output"}]
    assert "must-not-appear" not in correction
    assert "postgresql://" not in correction


def test_compact_finalization_context_retains_deterministic_evidence_without_raw_history() -> None:
    state = {
        "context": _context(),
        "evidence_refs": [],
        "reconciliation": {"potential_exposure": "25.00", "currency": "USD"},
        "supported_actions": ["NO_ACTION", "HOLD_INVOICE"],
        "tool_history": [
            {
                "tool": "check_duplicate_payment",
                "result": {
                    "status": "SUCCESS",
                    "data": {"candidates": [{"record_id": "payment-1"}]},
                    "raw_payload": "x" * 5000,
                },
            },
            {
                "tool": "compare_supplier_bank",
                "result": {
                    "status": "SUCCESS",
                    "data": {"comparison_status": "MATCH"},
                    "secret_note": "ignore",
                },
            },
        ],
    }

    compact = build_finalization_context(state)
    encoded = json.dumps(compact)

    assert compact["reconciliation"]["potential_exposure"] == "25.00"
    assert compact["duplicatePayment"]["candidates"][0]["record_id"] == "payment-1"
    assert compact["supplierBankComparison"]["comparison_status"] == "MATCH"
    assert "raw_payload" not in encoded
    assert "secret_note" not in encoded
    assert len(encoded) < 1500


def test_contract_rejects_invalid_action_enum_and_missing_required_fields() -> None:
    invalid = json.loads(_valid_output())
    invalid["recommended_action"] = "PAY_NOW"
    invalid.pop("limitations")

    with pytest.raises(ValueError):
        InvestigationOutput.model_validate(invalid)
