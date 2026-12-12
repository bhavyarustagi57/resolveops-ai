from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ToolContext:
    """Authorization scope supplied by the server, never by model arguments."""

    session_id: UUID
    case_id: UUID
