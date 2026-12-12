import re
from collections.abc import Mapping, Sequence
from typing import Any

REDACTED = "[REDACTED]"
_CREDENTIAL_URL = re.compile(r"(?i)([a-z][a-z0-9+.-]*://[^\s:/]+:)([^@\s]+)(@)")
_NAMED_SECRET = re.compile(
    r"(?i)\b(password|passwd|pwd|token|api[_-]?key|authorization)\b(\s*[:=]\s*)([^\s,;]+)"
)


def _redact_text(value: str, secrets: Sequence[str]) -> str:
    result = value
    for secret in secrets:
        if secret:
            result = result.replace(secret, REDACTED)
    result = _CREDENTIAL_URL.sub(rf"\1{REDACTED}\3", result)
    return _NAMED_SECRET.sub(rf"\1\2{REDACTED}", result)


def redact_sensitive(value: Any, *, secrets: Sequence[str] = ()) -> Any:
    """Return a serializable copy with explicit and common credential forms removed."""
    if isinstance(value, BaseException):
        chain: list[str] = []
        current: BaseException | None = value
        while current is not None:
            chain.append(_redact_text(f"{type(current).__name__}: {current}", secrets))
            current = current.__cause__ or current.__context__
        return {"error": chain[0], "chain": chain[1:]}
    if isinstance(value, str):
        return _redact_text(value, secrets)
    if isinstance(value, Mapping):
        return {str(key): redact_sensitive(item, secrets=secrets) for key, item in value.items()}
    if isinstance(value, Sequence) and not isinstance(value, (bytes, bytearray)):
        return [redact_sensitive(item, secrets=secrets) for item in value]
    return value
