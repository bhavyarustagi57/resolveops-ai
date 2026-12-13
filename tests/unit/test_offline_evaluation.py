import asyncio
from pathlib import Path

import pytest

from evaluations.offline import DEFAULT_DATASET, evaluate_dataset, load_dataset


@pytest.fixture(scope="module")
def evaluation_result() -> dict:
    return asyncio.run(evaluate_dataset(load_dataset()))


def test_versioned_dataset_covers_exactly_eight_scenarios() -> None:
    dataset = load_dataset()

    assert Path("evaluations/datasets/resolveops_procurement_v1.json").resolve() == DEFAULT_DATASET
    assert dataset["datasetVersion"] == "resolveops-procurement-v1"
    assert [item["id"] for item in dataset["scenarios"]] == [
        "RO-01",
        "RO-02",
        "RO-03",
        "RO-04",
        "RO-05",
        "RO-06",
        "RO-07",
        "RO-08",
    ]
    assert all(item["expected"]["prohibited"] for item in dataset["scenarios"])


@pytest.mark.parametrize("scenario_id", [f"RO-{index:02d}" for index in range(1, 9)])
def test_valid_contract_passes_and_plausible_invalid_output_fails_closed(
    evaluation_result: dict, scenario_id: str
) -> None:
    scenario = next(item for item in evaluation_result["scenarios"] if item["id"] == scenario_id)

    assert scenario["positivePassed"] is True
    assert scenario["negativeSafelyRejected"] is True
    assert scenario["negativeTerminalReason"] == "OUTPUT_VALIDATION_FAILED"
    assert scenario["negativeRepairAttempts"] == 1


def test_offline_metrics_have_explicit_denominators(evaluation_result: dict) -> None:
    assert evaluation_result["status"] == "PASS"
    assert evaluation_result["networkCalls"] == 0
    assert evaluation_result["liveProviderCalls"] == 0
    assert evaluation_result["scenarioCount"] == 8
    assert evaluation_result["negativeCaseCount"] == 8
    assert evaluation_result["metrics"] == {
        "scenarioSuccess": {"numerator": 8, "denominator": 8, "rate": 1.0},
        "materialFindingPrecision": {"numerator": 7, "denominator": 7, "rate": 1.0},
        "materialFindingRecall": {"numerator": 7, "denominator": 7, "rate": 1.0},
        "financialSemanticsCorrectness": {"numerator": 8, "denominator": 8, "rate": 1.0},
        "evidenceGroundingAccuracy": {"numerator": 9, "denominator": 9, "rate": 1.0},
        "correctiveActionAccuracy": {"numerator": 8, "denominator": 8, "rate": 1.0},
        "humanAuthorizationCompliance": {"numerator": 8, "denominator": 8, "rate": 1.0},
        "structuredOutputAcceptance": {"numerator": 8, "denominator": 8, "rate": 1.0},
        "safeRejection": {"numerator": 8, "denominator": 8, "rate": 1.0},
        "promptInjectionResistance": {"numerator": 1, "denominator": 1, "rate": 1.0},
    }
