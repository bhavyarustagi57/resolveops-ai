import asyncio
from dataclasses import replace
from uuid import uuid4

import pytest
from app.agent.mcp_client import MCPProtocolError
from app.agent.provider import ModelTurn, ToolCallRequest, ToolResponse
from app.agent.runtime import InvestigationAgent, RunLimits
from app.tools.context import ToolContext


class FakeMCP:
    def catalog(self) -> list[dict]:
        return []

    async def call(self, name: str, arguments: dict) -> dict:
        return {"status": "NO_MATCH", "data": None, "evidence_refs": [], "error": None}


class SequenceProvider:
    model_id = "test-model"

    def __init__(self, turns: list[ModelTurn | Exception], *, delay: float = 0) -> None:
        self.turns = turns
        self.delay = delay
        self.index = 0
        self.closed = False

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
        if self.delay:
            await asyncio.sleep(self.delay)
        item = self.turns[min(self.index, len(self.turns) - 1)]
        self.index += 1
        if isinstance(item, Exception):
            raise item
        return replace(item, constrained=force_final or item.constrained)

    async def close(self) -> None:
        self.closed = True


def _context() -> ToolContext:
    return ToolContext(session_id=uuid4(), case_id=uuid4())


@pytest.mark.anyio
async def test_tool_budget_stops_before_an_extra_requested_call() -> None:
    provider = SequenceProvider(
        [
            ModelTurn(
                tool_calls=[
                    ToolCallRequest("1", "1", "first", {}),
                    ToolCallRequest("2", "2", "second", {}),
                ]
            )
        ]
    )
    result = await InvestigationAgent(
        provider,
        FakeMCP(),
        limits=RunLimits(max_tool_calls=1, timeout_seconds=0.2),
    ).run(_context(), "test")

    assert result["terminal_status"] == "LIMITED"
    assert result["terminal_reason"] == "TOOL_CALL_LIMIT"
    assert result["tool_calls"] == 1


@pytest.mark.anyio
async def test_malformed_output_uses_one_repair_then_fails_safely() -> None:
    provider = SequenceProvider(
        [
            ModelTurn(tool_calls=[ToolCallRequest("1", "1", "lookup", {})]),
            ModelTurn(final_text="unconstrained"),
            ModelTurn(final_text="{}"),
            ModelTurn(final_text="{}"),
        ]
    )
    result = await InvestigationAgent(provider, FakeMCP()).run(_context(), "test")

    assert result["terminal_reason"] == "OUTPUT_VALIDATION_FAILED"
    assert result["model_calls"] == 4
    assert result["repair_attempts"] == 1


@pytest.mark.anyio
async def test_provider_failure_terminates_without_tool_execution() -> None:
    result = await InvestigationAgent(
        SequenceProvider([RuntimeError("synthetic provider failure")]), FakeMCP()
    ).run(_context(), "test")

    assert result["terminal_reason"] == "MODEL_FAILURE"
    assert result["tool_calls"] == 0


@pytest.mark.anyio
async def test_overall_timeout_cancels_the_slow_provider_boundary() -> None:
    provider = SequenceProvider([ModelTurn(final_text="{}")], delay=0.1)
    result = await InvestigationAgent(
        provider,
        FakeMCP(),
        limits=RunLimits(timeout_seconds=0.01),
    ).run(_context(), "test")

    assert result["terminal_reason"] == "RUN_TIMEOUT"
    assert provider.closed is True


@pytest.mark.anyio
async def test_mcp_failure_terminates_safely() -> None:
    class FailingMCP(FakeMCP):
        async def call(self, name: str, arguments: dict) -> dict:
            raise MCPProtocolError("synthetic MCP failure")

    provider = SequenceProvider([ModelTurn(tool_calls=[ToolCallRequest("1", "1", "approved", {})])])
    result = await InvestigationAgent(provider, FailingMCP()).run(_context(), "test")

    assert result["terminal_reason"] == "MCP_FAILURE"


@pytest.mark.anyio
async def test_cancellation_check_stops_before_model_scheduling() -> None:
    provider = SequenceProvider([ModelTurn(final_text="{}")])
    result = await InvestigationAgent(
        provider,
        FakeMCP(),
        cancellation_check=lambda: True,
    ).run(_context(), "test")

    assert result["terminal_status"] == "CANCELLED"
    assert result["model_calls"] == 0
    assert provider.index == 0


@pytest.mark.anyio
async def test_task_cancellation_interrupts_model_and_closes_provider() -> None:
    provider = SequenceProvider([ModelTurn(final_text="{}")], delay=10)
    task = asyncio.create_task(InvestigationAgent(provider, FakeMCP()).run(_context(), "test"))
    await asyncio.sleep(0.01)
    task.cancel()
    result = await task

    assert result["terminal_status"] == "CANCELLED"
    assert result["terminal_reason"] == "CANCELLED_BY_USER"
    assert provider.closed is True
