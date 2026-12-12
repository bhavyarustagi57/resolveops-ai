from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol


class EventSink(Protocol):
    def emit(self, event_type: str, payload: dict[str, Any]) -> None: ...


@dataclass(slots=True)
class MemoryEventSink:
    run_id: str
    events: list[dict[str, Any]] = field(default_factory=list)

    def emit(self, event_type: str, payload: dict[str, Any]) -> None:
        self.events.append(
            {
                "schemaVersion": 1,
                "runId": self.run_id,
                "sequence": len(self.events) + 1,
                "occurredAt": datetime.now(UTC).isoformat(),
                "type": event_type,
                "payload": payload,
            }
        )
