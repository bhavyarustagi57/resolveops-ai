import json
import logging
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

request_id_context: ContextVar[str | None] = ContextVar("request_id", default=None)

ALLOWED_FIELDS = {
    "request_id",
    "investigation_id",
    "session_id",
    "case_id",
    "proposal_id",
    "lifecycle_state",
    "logical_model_call",
    "provider_attempt",
    "retry_count",
    "provider_http_status",
    "provider_error_category",
    "tool_name",
    "outcome",
    "duration_ms",
    "known_tokens",
    "usage_completeness",
    "validation_category",
    "terminal_category",
    "http_method",
    "http_path",
    "http_status",
}


def sanitize_log_fields(fields: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in fields.items() if key in ALLOWED_FIELDS}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
        }
        contextual_id = getattr(record, "request_id", None) or request_id_context.get()
        if contextual_id:
            payload["request_id"] = contextual_id
        payload.update(
            sanitize_log_fields(
                {key: value for key, value in record.__dict__.items() if key not in payload}
            )
        )
        return json.dumps(payload, separators=(",", ":"), default=str)


def configure_structured_logging() -> None:
    logger = logging.getLogger("resolveops")
    if not any(getattr(handler, "_resolveops_json", False) for handler in logger.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        handler._resolveops_json = True  # type: ignore[attr-defined]
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
