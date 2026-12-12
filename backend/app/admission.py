from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import AgentRun, DemoSession

ACTIVE_RUN_STATES = {"QUEUED", "RUNNING", "CANCEL_REQUESTED"}
_SESSION_LOCK = 724001
_RUN_LOCK = 724002


def enforce_session_admission(
    db: Session, *, max_active: int, creation_limit: int, window_seconds: int
) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _SESSION_LOCK})
    now = datetime.now(UTC)
    active = db.scalar(
        select(func.count()).select_from(DemoSession).where(DemoSession.expires_at > now)
    )
    recent = db.scalar(
        select(func.count())
        .select_from(DemoSession)
        .where(DemoSession.created_at >= now - timedelta(seconds=window_seconds))
    )
    if (active or 0) >= max_active or (recent or 0) >= creation_limit:
        raise AppError("SESSION_LIMIT_REACHED", "Demo session capacity is temporarily full", 429)


def enforce_investigation_admission(
    db: Session,
    *,
    session_id: UUID,
    max_active: int,
    session_limit: int,
    window_seconds: int,
) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _RUN_LOCK})
    active = db.scalar(
        select(func.count()).select_from(AgentRun).where(AgentRun.status.in_(ACTIVE_RUN_STATES))
    )
    recent = db.scalar(
        select(func.count())
        .select_from(AgentRun)
        .where(
            AgentRun.session_id == session_id,
            AgentRun.started_at >= datetime.now(UTC) - timedelta(seconds=window_seconds),
        )
    )
    if (active or 0) >= max_active:
        raise AppError(
            "INVESTIGATION_CAPACITY_REACHED", "Investigation capacity is temporarily full", 429
        )
    if (recent or 0) >= session_limit:
        raise AppError(
            "INVESTIGATION_RATE_LIMITED",
            "This demo session has reached its investigation limit",
            429,
        )
