"""Run a small real Gemini tool-call round trip outside the pytest suite."""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Literal

from app.config import get_settings
from google import genai
from google.genai import types
from pydantic import BaseModel


class SmokeCompletion(BaseModel):
    status: Literal["verified"]
    echoed_code: int


def usage(response: object) -> dict[str, int | None]:
    metadata = getattr(response, "usage_metadata", None)
    return {
        "promptTokens": getattr(metadata, "prompt_token_count", None),
        "outputTokens": getattr(metadata, "candidates_token_count", None),
        "totalTokens": getattr(metadata, "total_token_count", None),
    }


def main() -> None:
    settings = get_settings()
    if settings.gemini_api_key is None:
        raise RuntimeError("GEMINI_API_KEY is not configured")
    model_id = settings.llm_model.strip() or "gemini-3.5-flash-lite"
    client = genai.Client(api_key=settings.gemini_api_key.get_secret_value())
    declaration = types.FunctionDeclaration(
        name="lookup_approved_code",
        description="Return the deterministic approved code for a test key.",
        parameters_json_schema={
            "type": "object",
            "properties": {"key": {"type": "string"}},
            "required": ["key"],
            "additionalProperties": False,
        },
    )
    tool = types.Tool(function_declarations=[declaration])
    prompt = "Call lookup_approved_code exactly once with key phase-two, then use its result."
    first_config = types.GenerateContentConfig(
        tools=[tool],
        tool_config=types.ToolConfig(
            function_calling_config=types.FunctionCallingConfig(
                mode="ANY", allowed_function_names=["lookup_approved_code"]
            )
        ),
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        max_output_tokens=128,
        temperature=0,
    )
    started = time.perf_counter()
    first = client.models.generate_content(model=model_id, contents=prompt, config=first_config)
    first_ms = round((time.perf_counter() - started) * 1000)
    calls = first.function_calls or []
    if len(calls) != 1 or calls[0].name != "lookup_approved_code":
        raise RuntimeError("Gemini did not return the required native function call")
    arguments = dict(calls[0].args or {})
    if arguments != {"key": "phase-two"}:
        raise RuntimeError("Gemini returned unexpected function arguments")

    function_result = {"key": arguments["key"], "approved_code": 42}
    user_content = types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
    function_call_content = first.candidates[0].content
    function_response_content = types.Content(
        role="user",
        parts=[
            types.Part.from_function_response(
                name="lookup_approved_code", response={"result": function_result}
            )
        ],
    )
    final_config = types.GenerateContentConfig(
        tools=[tool],
        tool_config=types.ToolConfig(
            function_calling_config=types.FunctionCallingConfig(mode="NONE")
        ),
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        response_mime_type="application/json",
        response_schema=SmokeCompletion,
        max_output_tokens=128,
        temperature=0,
    )
    started = time.perf_counter()
    final = client.models.generate_content(
        model=model_id,
        contents=[user_content, function_call_content, function_response_content],
        config=final_config,
    )
    final_ms = round((time.perf_counter() - started) * 1000)
    parsed = SmokeCompletion.model_validate_json(final.text or "")
    if parsed.echoed_code != 42:
        raise RuntimeError("Gemini final response did not preserve the tool result")
    client.close()

    evidence = {
        "verifiedAt": datetime.now(UTC).isoformat(),
        "provider": "gemini",
        "model": model_id,
        "sdk": f"google-genai=={version('google-genai')}",
        "nativeToolCall": True,
        "toolName": calls[0].name,
        "toolArgumentsValidated": True,
        "toolResultReturned": True,
        "structuredCompletionValidated": True,
        "firstCallLatencyMs": first_ms,
        "finalCallLatencyMs": final_ms,
        "firstCallUsage": usage(first),
        "finalCallUsage": usage(final),
    }
    evidence_path = Path("artifacts/provider-smoke/gemini-tool-call.json")
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
