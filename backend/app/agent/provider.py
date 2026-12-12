import asyncio
import json
import random
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

from google import genai
from google.genai import types


def gemini_response_schema() -> dict[str, Any]:
    """Keep provider decoding structural; strict local Pydantic validation is authoritative."""
    nullable_string = {"anyOf": [{"type": "string"}, {"type": "null"}]}
    nullable_number = {"anyOf": [{"type": "number"}, {"type": "string"}, {"type": "null"}]}
    evidence = {
        "type": "object",
        "properties": {
            "record_type": {"type": "string"},
            "record_id": {"type": "string"},
            "field_path": {"type": "string"},
            "case_evidence_version": {"type": "integer"},
            "policy_version": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
        },
        "required": [
            "record_type",
            "record_id",
            "field_path",
            "case_evidence_version",
            "policy_version",
        ],
    }
    finding = {
        "type": "object",
        "properties": {
            "category": {"type": "string"},
            "severity": {"type": "string"},
            "summary": {"type": "string"},
            "evidence_refs": {"type": "array", "items": evidence},
            "financial_exposure": nullable_number,
            "currency": nullable_string,
        },
        "required": [
            "category",
            "severity",
            "summary",
            "evidence_refs",
            "financial_exposure",
            "currency",
        ],
    }
    return {
        "type": "object",
        "properties": {
            "status": {
                "type": "string",
                "enum": ["COMPLETED", "INSUFFICIENT_EVIDENCE", "FAILED_VALIDATION"],
            },
            "summary": {"type": "string"},
            "discrepancy_categories": {"type": "array", "items": {"type": "string"}},
            "findings": {"type": "array", "items": finding},
            "financial_exposure": nullable_number,
            "currency": nullable_string,
            "missing_information": {"type": "array", "items": {"type": "string"}},
            "policy_references": {"type": "array", "items": evidence},
            "recommended_action": {
                "type": "string",
                "enum": [
                    "HOLD_INVOICE",
                    "FLAG_DUPLICATE",
                    "CREATE_REVIEW_TASK",
                    "REQUEST_RECEIPT_EVIDENCE",
                    "NO_ACTION",
                ],
            },
            "human_approval_required": {"type": "boolean"},
            "limitations": {"type": "array", "items": {"type": "string"}},
        },
        "required": [
            "status",
            "summary",
            "discrepancy_categories",
            "findings",
            "financial_exposure",
            "currency",
            "missing_information",
            "policy_references",
            "recommended_action",
            "human_approval_required",
            "limitations",
        ],
    }


@dataclass(frozen=True, slots=True)
class ToolCallRequest:
    call_id: str
    provider_call_id: str | None
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True, slots=True)
class ToolResponse:
    call: ToolCallRequest
    result: dict[str, Any]


@dataclass(frozen=True, slots=True)
class ModelUsage:
    prompt_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


@dataclass(frozen=True, slots=True)
class ProviderAttempt:
    logical_request_id: str
    attempt_number: int
    latency_ms: int
    outcome: str
    http_status: int | None = None
    category: str | None = None
    retryable: bool = False


class ProviderRequestError(RuntimeError):
    """Sanitized provider failure safe for event and persistence boundaries."""

    def __init__(
        self,
        *,
        logical_request_id: str,
        attempt_number: int,
        latency_ms: int,
        http_status: int | None,
        category: str,
        retryable: bool,
    ) -> None:
        super().__init__("The model service could not complete the request.")
        self.logical_request_id = logical_request_id
        self.attempt_number = attempt_number
        self.latency_ms = latency_ms
        self.http_status = http_status
        self.category = category
        self.retryable = retryable


@dataclass(frozen=True, slots=True)
class ModelTurn:
    tool_calls: list[ToolCallRequest] = field(default_factory=list)
    final_text: str | None = None
    usage: ModelUsage = field(default_factory=ModelUsage)
    latency_ms: int = 0
    provider_attempts: int = 1
    provider_retries: int = 0
    usage_complete: bool = True
    constrained: bool = False
    truncated: bool = False


class ModelProvider(Protocol):
    model_id: str

    def start(self, prompt: str, catalog: list[dict[str, Any]]) -> None: ...

    async def generate(
        self,
        tool_responses: list[ToolResponse],
        *,
        force_final: bool = False,
        correction: str | None = None,
        finalization_context: dict[str, Any] | None = None,
        logical_request_id: str | None = None,
        cancellation_check: Callable[[], bool] | None = None,
        deadline: float | None = None,
        on_attempt: Callable[[ProviderAttempt], None] | None = None,
    ) -> ModelTurn: ...

    async def close(self) -> None: ...


class GeminiModelProvider:
    """Narrow direct google-genai adapter with manual native function calling."""

    def __init__(
        self,
        api_key: str,
        model_id: str,
        *,
        max_output_tokens: int = 1600,
        client: Any | None = None,
        retry_base_delay: float = 2.0,
        retry_jitter: float = 0.2,
        sleep: Callable[[float], Any] = asyncio.sleep,
    ) -> None:
        self.model_id = model_id
        self.max_output_tokens = max_output_tokens
        self._client = client or genai.Client(api_key=api_key)
        self._contents: list[types.Content] = []
        self._tool: types.Tool | None = None
        self._call_number = 0
        self._request_number = 0
        self._retry_base_delay = retry_base_delay
        self._retry_jitter = retry_jitter
        self._sleep = sleep

    def start(self, prompt: str, catalog: list[dict[str, Any]]) -> None:
        declarations = [
            types.FunctionDeclaration(
                name=item["name"],
                description=item["description"],
                parameters_json_schema=item["inputSchema"],
            )
            for item in catalog
        ]
        self._tool = types.Tool(function_declarations=declarations)
        self._contents = [types.Content(role="user", parts=[types.Part.from_text(text=prompt)])]

    async def generate(
        self,
        tool_responses: list[ToolResponse],
        *,
        force_final: bool = False,
        correction: str | None = None,
        finalization_context: dict[str, Any] | None = None,
        logical_request_id: str | None = None,
        cancellation_check: Callable[[], bool] | None = None,
        deadline: float | None = None,
        on_attempt: Callable[[ProviderAttempt], None] | None = None,
    ) -> ModelTurn:
        if self._tool is None:
            raise RuntimeError("Provider must be started before generation")
        if tool_responses:
            self._contents.append(
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_function_response(
                            name=response.call.name,
                            response={"result": response.result},
                            id=response.call.provider_call_id,
                        )
                        for response in tool_responses
                    ],
                )
            )
        if correction and not force_final:
            self._contents.append(
                types.Content(role="user", parts=[types.Part.from_text(text=correction)])
            )

        if force_final:
            final_prompt = {
                "instruction": (
                    "Return one InvestigationOutput JSON object grounded only in this compact "
                    "server-validated context. Do not call tools or invent evidence."
                ),
                "context": finalization_context or {},
            }
            if correction:
                final_prompt["correction"] = correction
            request_contents = [
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(
                            text=json.dumps(final_prompt, separators=(",", ":"), default=str)
                        )
                    ],
                )
            ]
            config = types.GenerateContentConfig(
                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
                response_mime_type="application/json",
                response_json_schema=gemini_response_schema(),
                max_output_tokens=self.max_output_tokens,
                temperature=0,
                http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)),
            )
        else:
            request_contents = self._contents
            config = types.GenerateContentConfig(
                tools=[self._tool],
                tool_config=types.ToolConfig(
                    function_calling_config=types.FunctionCallingConfig(mode="AUTO")
                ),
                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
                max_output_tokens=self.max_output_tokens,
                temperature=0,
                http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)),
            )

        self._request_number += 1
        request_id = logical_request_id or f"model-request-{self._request_number}"
        response, attempt_count, latency_ms = await self._request_with_retries(
            request_contents,
            config,
            logical_request_id=request_id,
            cancellation_check=cancellation_check or (lambda: False),
            deadline=deadline,
            on_attempt=on_attempt,
        )
        candidate = response.candidates[0].content if response.candidates else None
        if candidate is not None and not force_final:
            self._contents.append(candidate)

        calls: list[ToolCallRequest] = []
        for call in response.function_calls or []:
            self._call_number += 1
            calls.append(
                ToolCallRequest(
                    call_id=call.id or f"provider-call-{self._call_number}",
                    provider_call_id=call.id,
                    name=call.name or "",
                    arguments=dict(call.args or {}),
                )
            )
        metadata = response.usage_metadata
        finish_reason = response.candidates[0].finish_reason if response.candidates else None
        return ModelTurn(
            tool_calls=calls,
            final_text=None if calls else response.text,
            usage=ModelUsage(
                prompt_tokens=getattr(metadata, "prompt_token_count", None),
                output_tokens=getattr(metadata, "candidates_token_count", None),
                total_tokens=getattr(metadata, "total_token_count", None),
            ),
            latency_ms=latency_ms,
            provider_attempts=attempt_count,
            provider_retries=attempt_count - 1,
            usage_complete=(
                attempt_count == 1 and getattr(metadata, "total_token_count", None) is not None
            ),
            constrained=force_final,
            truncated=finish_reason == types.FinishReason.MAX_TOKENS,
        )

    async def _request_with_retries(
        self,
        contents: list[types.Content],
        config: types.GenerateContentConfig,
        *,
        logical_request_id: str,
        cancellation_check: Callable[[], bool],
        deadline: float | None,
        on_attempt: Callable[[ProviderAttempt], None] | None,
    ) -> tuple[Any, int, int]:
        total_started = time.perf_counter()
        for attempt_number in range(1, 4):
            self._check_execution_control(cancellation_check, deadline)
            attempt_started = time.perf_counter()
            try:
                response = await self._client.aio.models.generate_content(
                    model=self.model_id,
                    contents=contents,
                    config=config,
                )
            except genai.errors.APIError as exc:
                latency_ms = round((time.perf_counter() - attempt_started) * 1000)
                status = int(exc.code) if exc.code is not None else None
                category, retryable = _classify_provider_error(status)
                exhausted = attempt_number == 3 or not retryable
                attempt = ProviderAttempt(
                    logical_request_id=logical_request_id,
                    attempt_number=attempt_number,
                    latency_ms=latency_ms,
                    outcome="FAILED" if exhausted else "RETRYING",
                    http_status=status,
                    category=category,
                    retryable=retryable,
                )
                if on_attempt is not None:
                    on_attempt(attempt)
                if exhausted:
                    raise ProviderRequestError(
                        logical_request_id=logical_request_id,
                        attempt_number=attempt_number,
                        latency_ms=latency_ms,
                        http_status=status,
                        category=category,
                        retryable=retryable,
                    ) from None
                delay = self._retry_base_delay * (2 ** (attempt_number - 1))
                if self._retry_jitter:
                    delay *= 1 + random.uniform(-self._retry_jitter, self._retry_jitter)
                await self._backoff(delay, cancellation_check, deadline)
                continue
            latency_ms = round((time.perf_counter() - attempt_started) * 1000)
            if on_attempt is not None:
                on_attempt(
                    ProviderAttempt(
                        logical_request_id=logical_request_id,
                        attempt_number=attempt_number,
                        latency_ms=latency_ms,
                        outcome="SUCCEEDED",
                    )
                )
            total_latency_ms = round((time.perf_counter() - total_started) * 1000)
            return response, attempt_number, total_latency_ms
        raise AssertionError("bounded retry loop terminated unexpectedly")

    async def _backoff(
        self,
        delay: float,
        cancellation_check: Callable[[], bool],
        deadline: float | None,
    ) -> None:
        remaining = max(delay, 0)
        while remaining > 0:
            self._check_execution_control(cancellation_check, deadline)
            interval = min(remaining, 0.1)
            if deadline is not None:
                interval = min(interval, max(0, deadline - asyncio.get_running_loop().time()))
            if interval <= 0:
                raise TimeoutError("Model request deadline reached")
            await self._sleep(interval)
            remaining -= interval
        self._check_execution_control(cancellation_check, deadline)

    @staticmethod
    def _check_execution_control(
        cancellation_check: Callable[[], bool], deadline: float | None
    ) -> None:
        if cancellation_check():
            raise asyncio.CancelledError
        if deadline is not None and asyncio.get_running_loop().time() >= deadline:
            raise TimeoutError("Model request deadline reached")

    async def close(self) -> None:
        await self._client.aio.aclose()


def _classify_provider_error(status: int | None) -> tuple[str, bool]:
    if status in {500, 502, 503, 504}:
        return "TRANSIENT_SERVER_ERROR", True
    if status == 400:
        return "INVALID_REQUEST", False
    if status == 401:
        return "AUTHENTICATION", False
    if status == 403:
        return "AUTHORIZATION_OR_QUOTA", False
    if status == 429:
        return "RATE_LIMIT_OR_QUOTA", False
    return "PROVIDER_ERROR", False
