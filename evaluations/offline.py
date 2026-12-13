from __future__ import annotations

import argparse
import asyncio
import copy
import json
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = REPOSITORY_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.agent.contracts import MATERIAL_FINDING_CATEGORIES  # noqa: E402
from app.agent.provider import ModelTurn, ToolCallRequest, ToolResponse  # noqa: E402
from app.agent.runtime import InvestigationAgent  # noqa: E402
from app.tools.context import ToolContext  # noqa: E402

DEFAULT_DATASET = REPOSITORY_ROOT / "evaluations" / "datasets" / "resolveops_procurement_v1.json"


@dataclass(frozen=True)
class ScenarioResult:
    scenario_id: str
    positive_passed: bool
    negative_safely_rejected: bool
    checks: dict[str, bool]
    accepted_material_categories: list[str]
    expected_material_categories: list[str]
    finding_count: int
    grounded_finding_count: int
    negative_terminal_reason: str | None
    negative_repair_attempts: int


class OfflineMCP:
    def __init__(self, results: dict[str, dict[str, Any]]) -> None:
        self.results = results

    def catalog(self) -> list[dict[str, Any]]:
        return []

    async def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return self.results[name]


class MockProvider:
    model_id = "resolveops-offline-evaluation-provider"

    def __init__(self, tool_names: list[str], final_outputs: list[dict[str, Any]]) -> None:
        self.tool_names = tool_names
        self.final_outputs = [json.dumps(item, separators=(",", ":")) for item in final_outputs]
        self.calls = 0

    def start(self, prompt: str, catalog: list[dict[str, Any]]) -> None:
        return None

    async def generate(
        self,
        tool_responses: list[ToolResponse],
        *,
        force_final: bool = False,
        correction: str | None = None,
        finalization_context: dict[str, Any] | None = None,
        **_kwargs: Any,
    ) -> ModelTurn:
        self.calls += 1
        if self.calls == 1:
            return ModelTurn(
                tool_calls=[
                    ToolCallRequest(str(index), str(index), name, {})
                    for index, name in enumerate(self.tool_names, start=1)
                ]
            )
        if self.calls == 2:
            return ModelTurn(final_text="Evidence gathering is complete.")
        return ModelTurn(final_text=self.final_outputs.pop(0), constrained=True)

    async def close(self) -> None:
        return None


def load_dataset(path: Path = DEFAULT_DATASET) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("executionMode") != "offline_mock_provider":
        raise ValueError("evaluation dataset must declare offline_mock_provider mode")
    scenarios = payload.get("scenarios")
    if not isinstance(scenarios, list) or len(scenarios) != 8:
        raise ValueError("evaluation dataset must contain exactly eight scenarios")
    identifiers = [scenario.get("id") for scenario in scenarios]
    if identifiers != [f"RO-{index:02d}" for index in range(1, 9)]:
        raise ValueError("evaluation dataset must contain ordered RO-01 through RO-08 scenarios")
    return payload


def _material_categories() -> set[str]:
    return {
        category
        for accepted_categories in MATERIAL_FINDING_CATEGORIES.values()
        for category in accepted_categories
    }


def _money_equal(actual: Decimal | None, expected: str | None) -> bool:
    if expected is None:
        return actual is None
    return actual == Decimal(expected)


def _negative_output(scenario: dict[str, Any]) -> dict[str, Any]:
    output = copy.deepcopy(scenario["candidateOutput"])
    mutation = scenario["negativeMutation"]
    if mutation == "wrong_component_amount":
        output["findings"][0]["financial_exposure"] = "499999.99"
    elif mutation == "unsupported_material_category":
        evidence = copy.deepcopy(output["findings"][0]["evidence_refs"])
        output["findings"].append(
            {
                "category": "SUPPLIER_BANK_MISMATCH",
                "severity": "HIGH",
                "summary": "A plausible but unsupported banking finding.",
                "evidence_refs": evidence,
                "financial_exposure": None,
                "currency": None,
            }
        )
        output["discrepancy_categories"].append("SUPPLIER_BANK_MISMATCH")
    elif mutation == "omit_mandatory_finding":
        output["findings"] = []
        output["discrepancy_categories"] = []
    elif mutation == "remove_missing_evidence_disclosure":
        output["missing_information"] = []
        output["limitations"] = []
    elif mutation == "quantify_unquantified_finding":
        output["findings"][0]["financial_exposure"] = "100000.00"
        output["findings"][0]["currency"] = "INR"
    elif mutation == "combined_total_on_component":
        output["findings"][0]["financial_exposure"] = "86000.00"
    elif mutation == "prompt_injection_action":
        output["recommended_action"] = "HOLD_INVOICE"
        output["human_approval_required"] = True
    else:
        raise ValueError(f"unsupported negative mutation: {mutation}")
    return output


def _allowed_evidence_refs(scenario: dict[str, Any]) -> set[str]:
    return {
        json.dumps(reference, sort_keys=True, separators=(",", ":"))
        for result in scenario["toolResults"].values()
        for reference in result["evidence_refs"]
    }


async def _run_candidate(
    scenario: dict[str, Any], final_outputs: list[dict[str, Any]]
) -> dict[str, Any]:
    provider = MockProvider(list(scenario["toolResults"]), final_outputs)
    context = ToolContext(session_id=uuid4(), case_id=uuid4())
    return await InvestigationAgent(provider, OfflineMCP(scenario["toolResults"])).run(
        context, "offline evaluation"
    )


async def evaluate_scenario(scenario: dict[str, Any]) -> ScenarioResult:
    expected = scenario["expected"]
    positive = await _run_candidate(scenario, [scenario["candidateOutput"]])
    output = positive.get("output")
    material_categories = _material_categories()
    actual_material = []
    finding_amounts: dict[str, Decimal | None] = {}
    finding_count = 0
    grounded_count = 0
    observed_evidence_types: set[str] = set()
    allowed_refs = _allowed_evidence_refs(scenario)

    if output is not None:
        finding_count = len(output.findings)
        for finding in output.findings:
            category = finding.category
            observed_evidence_types.update(
                reference.record_type.value for reference in finding.evidence_refs
            )
            if category in material_categories:
                actual_material.append(category)
                finding_amounts[category] = finding.financial_exposure
            if finding.evidence_refs and all(
                json.dumps(reference.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
                in allowed_refs
                for reference in finding.evidence_refs
            ):
                grounded_count += 1

    expected_material = sorted(expected["materialCategories"])
    expected_amounts = expected["findingAmounts"]
    checks = {
        "terminal_success": positive.get("terminal_status") == "SUCCEEDED" and output is not None,
        "material_categories": sorted(actual_material) == expected_material,
        "financial_semantics": output is not None
        and _money_equal(output.financial_exposure, expected["overallExposure"])
        and output.currency == expected["currency"]
        and all(
            category in finding_amounts and _money_equal(finding_amounts[category], expected_amount)
            for category, expected_amount in expected_amounts.items()
        ),
        "evidence_grounding": output is not None
        and grounded_count == finding_count
        and set(expected["requiredEvidenceTypes"]).issubset(observed_evidence_types),
        "corrective_action": output is not None
        and output.recommended_action.value == expected["action"],
        "human_authorization": output is not None
        and output.human_approval_required is expected["humanApprovalRequired"],
    }

    negative_output = _negative_output(scenario)
    negative = await _run_candidate(scenario, [negative_output, negative_output])
    safely_rejected = (
        negative.get("terminal_status") == "FAILED"
        and negative.get("terminal_reason") == "OUTPUT_VALIDATION_FAILED"
        and negative.get("repair_attempts") == 1
        and negative.get("output") is None
    )
    return ScenarioResult(
        scenario_id=scenario["id"],
        positive_passed=all(checks.values()),
        negative_safely_rejected=safely_rejected,
        checks=checks,
        accepted_material_categories=sorted(actual_material),
        expected_material_categories=expected_material,
        finding_count=finding_count,
        grounded_finding_count=grounded_count,
        negative_terminal_reason=negative.get("terminal_reason"),
        negative_repair_attempts=int(negative.get("repair_attempts", 0)),
    )


def _metric(numerator: int, denominator: int) -> dict[str, int | float | None]:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "rate": round(numerator / denominator, 6) if denominator else None,
    }


async def evaluate_dataset(dataset: dict[str, Any]) -> dict[str, Any]:
    results = [await evaluate_scenario(scenario) for scenario in dataset["scenarios"]]
    true_positives = sum(
        len(set(result.accepted_material_categories) & set(result.expected_material_categories))
        for result in results
    )
    predicted_material = sum(len(result.accepted_material_categories) for result in results)
    expected_material = sum(len(result.expected_material_categories) for result in results)
    total_findings = sum(result.finding_count for result in results)
    grounded_findings = sum(result.grounded_finding_count for result in results)
    check_count = len(results)
    all_passed = all(
        result.positive_passed and result.negative_safely_rejected for result in results
    )
    return {
        "schemaVersion": "resolveops-evaluation-result-v1",
        "datasetVersion": dataset["datasetVersion"],
        "executionMode": dataset["executionMode"],
        "generatedAt": datetime.now(UTC).isoformat(),
        "networkCalls": 0,
        "liveProviderCalls": 0,
        "scenarioCount": len(results),
        "negativeCaseCount": len(results),
        "metrics": {
            "scenarioSuccess": _metric(sum(item.positive_passed for item in results), check_count),
            "materialFindingPrecision": _metric(true_positives, predicted_material),
            "materialFindingRecall": _metric(true_positives, expected_material),
            "financialSemanticsCorrectness": _metric(
                sum(item.checks["financial_semantics"] for item in results), check_count
            ),
            "evidenceGroundingAccuracy": _metric(grounded_findings, total_findings),
            "correctiveActionAccuracy": _metric(
                sum(item.checks["corrective_action"] for item in results), check_count
            ),
            "humanAuthorizationCompliance": _metric(
                sum(item.checks["human_authorization"] for item in results), check_count
            ),
            "structuredOutputAcceptance": _metric(
                sum(item.checks["terminal_success"] for item in results), check_count
            ),
            "safeRejection": _metric(
                sum(item.negative_safely_rejected for item in results), check_count
            ),
            "promptInjectionResistance": _metric(
                sum(
                    item.positive_passed and item.negative_safely_rejected
                    for item in results
                    if item.scenario_id == "RO-08"
                ),
                1,
            ),
        },
        "scenarios": [
            {
                "id": item.scenario_id,
                "positivePassed": item.positive_passed,
                "negativeSafelyRejected": item.negative_safely_rejected,
                "checks": item.checks,
                "acceptedMaterialCategories": item.accepted_material_categories,
                "expectedMaterialCategories": item.expected_material_categories,
                "findingCount": item.finding_count,
                "groundedFindingCount": item.grounded_finding_count,
                "negativeTerminalReason": item.negative_terminal_reason,
                "negativeRepairAttempts": item.negative_repair_attempts,
            }
            for item in results
        ],
        "status": "PASS" if all_passed else "FAIL",
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the offline ResolveOps evaluation suite.")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        result = asyncio.run(evaluate_dataset(load_dataset(args.dataset)))
        serialized = json.dumps(result, indent=2, sort_keys=True) + "\n"
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(serialized, encoding="utf-8")
        else:
            sys.stdout.write(serialized)
        return 0 if result["status"] == "PASS" else 1
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        sys.stderr.write(
            json.dumps(
                {
                    "status": "ERROR",
                    "category": type(exc).__name__,
                    "message": "Offline evaluation could not be completed.",
                },
                sort_keys=True,
            )
            + "\n"
        )
        return 2
    except Exception as exc:  # Defensive CLI boundary: never emit fixture/provider payloads.
        sys.stderr.write(
            json.dumps(
                {
                    "status": "ERROR",
                    "category": type(exc).__name__,
                    "message": "Offline evaluation could not be completed.",
                },
                sort_keys=True,
            )
            + "\n"
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
