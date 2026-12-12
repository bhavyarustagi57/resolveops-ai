import asyncio
from types import SimpleNamespace

import pytest
from app.agent.provider import (
    GeminiModelProvider,
    ProviderRequestError,
    ToolCallRequest,
    ToolResponse,
)
from google.genai import errors, types


def _response(*, text: str = "{}", total_tokens: int | None = 12, finish_reason="STOP"):
    candidate = SimpleNamespace(
        content=SimpleNamespace(role="model", parts=[]),
        finish_reason=types.FinishReason(finish_reason),
    )
    return SimpleNamespace(
        candidates=[candidate],
        function_calls=[],
        text=text,
        usage_metadata=SimpleNamespace(
            prompt_token_count=8,
            candidates_token_count=4,
            total_token_count=total_tokens,
        ),
    )


class FakeModels:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    async def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class FakeClient:
    def __init__(self, outcomes):
        self.models = FakeModels(outcomes)
        self.aio = SimpleNamespace(models=self.models, aclose=self._close)

    async def _close(self):
        return None


def _provider(outcomes, **kwargs):
    client = FakeClient(outcomes)
    options = {"retry_base_delay": 0, "retry_jitter": 0, **kwargs}
    provider = GeminiModelProvider(
        "synthetic-test-key",
        "test-model",
        client=client,
        **options,
    )
    provider.start("test prompt", [])
    return provider, client


@pytest.mark.anyio
async def test_http_503_retries_once_then_succeeds_with_sdk_retries_disabled() -> None:
    provider, client = _provider(
        [errors.ServerError(503, {"error": {"status": "UNAVAILABLE"}}), _response()]
    )
    attempts = []

    turn = await provider.generate([], logical_request_id="run:1", on_attempt=attempts.append)

    assert len(client.models.calls) == 2
    assert turn.provider_attempts == 2
    assert turn.provider_retries == 1
    assert turn.usage_complete is False
    assert [item.outcome for item in attempts] == ["RETRYING", "SUCCEEDED"]
    for call in client.models.calls:
        assert call["config"].http_options.retry_options.attempts == 1


@pytest.mark.anyio
async def test_default_backoff_uses_two_then_four_second_nominal_delays(monkeypatch) -> None:
    slept: list[float] = []
    checkpoints: list[float] = []

    async def record_sleep(delay: float) -> None:
        slept.append(delay)

    monkeypatch.setattr("app.agent.provider.random.uniform", lambda _low, _high: 0.0)
    client = FakeClient(
        [
            errors.ServerError(503, {}),
            errors.ServerError(503, {}),
            _response(),
        ]
    )
    provider = GeminiModelProvider(
        "synthetic-test-key",
        "test-model",
        client=client,
        sleep=record_sleep,
    )
    provider.start("test prompt", [])

    await provider.generate([], on_attempt=lambda _attempt: checkpoints.append(sum(slept)))

    assert checkpoints == pytest.approx([0, 2, 6])
    assert provider._retry_jitter == pytest.approx(0.2)


@pytest.mark.anyio
async def test_repeated_5xx_exhausts_exactly_three_attempts_with_sanitized_error() -> None:
    secret = "api_key=must-not-leak"
    provider, client = _provider(
        [errors.ServerError(503, {"error": {"message": secret}}) for _ in range(3)]
    )

    with pytest.raises(ProviderRequestError) as caught:
        await provider.generate([], logical_request_id="run:2")

    assert len(client.models.calls) == 3
    assert caught.value.http_status == 503
    assert caught.value.category == "TRANSIENT_SERVER_ERROR"
    assert caught.value.retryable is True
    assert caught.value.attempt_number == 3
    assert secret not in str(caught.value)


@pytest.mark.anyio
async def test_permanent_400_is_not_retried() -> None:
    provider, client = _provider(
        [errors.ClientError(400, {"error": {"status": "INVALID_ARGUMENT"}})]
    )

    with pytest.raises(ProviderRequestError) as caught:
        await provider.generate([], logical_request_id="run:3")

    assert len(client.models.calls) == 1
    assert caught.value.category == "INVALID_REQUEST"
    assert caught.value.retryable is False


@pytest.mark.anyio
async def test_http_429_is_classified_and_not_retried() -> None:
    provider, client = _provider(
        [errors.ClientError(429, {"error": {"status": "RESOURCE_EXHAUSTED"}})]
    )

    with pytest.raises(ProviderRequestError) as caught:
        await provider.generate([], logical_request_id="run:rate-limit")

    assert len(client.models.calls) == 1
    assert caught.value.http_status == 429
    assert caught.value.category == "RATE_LIMIT_OR_QUOTA"
    assert caught.value.retryable is False


@pytest.mark.anyio
async def test_cancellation_during_retry_backoff_stops_before_second_attempt() -> None:
    cancelled = False

    async def cancel_during_sleep(_delay: float) -> None:
        nonlocal cancelled
        cancelled = True

    provider, client = _provider(
        [errors.ServerError(503, {}), _response()],
        sleep=cancel_during_sleep,
        retry_base_delay=0.01,
    )

    with pytest.raises(asyncio.CancelledError):
        await provider.generate([], cancellation_check=lambda: cancelled)

    assert len(client.models.calls) == 1


@pytest.mark.anyio
async def test_expired_deadline_stops_before_provider_attempt() -> None:
    provider, client = _provider([_response()])

    with pytest.raises(TimeoutError):
        await provider.generate([], deadline=asyncio.get_running_loop().time() - 1)

    assert client.models.calls == []


@pytest.mark.anyio
async def test_retry_does_not_duplicate_function_response_history() -> None:
    provider, client = _provider([errors.ServerError(502, {}), _response()])
    response = ToolResponse(
        call=ToolCallRequest("local-1", "provider-1", "get_invoice_context", {}),
        result={"status": "SUCCESS"},
    )

    await provider.generate([response])

    assert len(provider._contents) == 3  # initial prompt, one function response, one candidate
    for call in client.models.calls:
        function_response_parts = [
            part
            for content in call["contents"]
            for part in content.parts
            if getattr(part, "function_response", None) is not None
        ]
        assert len(function_response_parts) == 1


@pytest.mark.anyio
async def test_constrained_finalization_uses_compact_context_schema_and_no_tools() -> None:
    provider, client = _provider([_response()])
    compact = {
        "caseId": "case-1",
        "invoiceId": "invoice-1",
        "evidenceRefs": [{"record_type": "invoice", "record_id": "invoice-1"}],
    }

    turn = await provider.generate([], force_final=True, finalization_context=compact)

    config = client.models.calls[0]["config"]
    contents = client.models.calls[0]["contents"]
    assert config.response_mime_type == "application/json"
    assert config.response_json_schema["required"]
    assert config.tools is None
    assert len(contents) == 1
    assert "case-1" in contents[0].parts[0].text
    assert "test prompt" not in contents[0].parts[0].text
    assert turn.constrained is True


@pytest.mark.anyio
async def test_max_tokens_finish_is_marked_truncated_for_safe_rejection() -> None:
    provider, _ = _provider([_response(finish_reason="MAX_TOKENS")])

    turn = await provider.generate([], force_final=True, finalization_context={"caseId": "x"})

    assert turn.truncated is True
