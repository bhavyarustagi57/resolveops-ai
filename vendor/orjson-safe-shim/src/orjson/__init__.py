"""Small stdlib-backed subset of orjson used by LangGraph's transitive clients."""

import dataclasses
import json
from collections.abc import Callable
from datetime import date, datetime
from typing import Any
from uuid import UUID

__resolveops_safe_shim__ = True
__version__ = "3.13.1+resolveops.1"

JSONDecodeError = json.JSONDecodeError
OPT_NON_STR_KEYS = 1
OPT_SERIALIZE_DATACLASS = 2
OPT_SERIALIZE_NUMPY = 4
OPT_SERIALIZE_UUID = 8
OPT_PASSTHROUGH_SUBCLASS = 16


class Fragment:
    def __init__(self, payload: bytes | str) -> None:
        self.payload = payload


class _Encoder(json.JSONEncoder):
    def __init__(self, *args: Any, fallback: Callable[[Any], Any] | None = None, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self.fallback = fallback

    def default(self, value: Any) -> Any:
        if isinstance(value, Fragment):
            return loads(value.payload)
        if isinstance(value, UUID):
            return str(value)
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        if dataclasses.is_dataclass(value) and not isinstance(value, type):
            return dataclasses.asdict(value)
        if hasattr(value, "tolist"):
            return value.tolist()
        if self.fallback is not None:
            return self.fallback(value)
        return super().default(value)


def dumps(
    value: Any,
    /,
    default: Callable[[Any], Any] | None = None,
    option: int | None = None,
) -> bytes:
    del option
    return json.dumps(
        value,
        cls=_Encoder,
        fallback=default,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")


def loads(value: bytes | bytearray | memoryview | str, /) -> Any:
    if isinstance(value, memoryview):
        value = value.tobytes()
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8")
    return json.loads(value)
