import asyncio
import logging
import re
from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.agent.persistence import apply_reconstructed_progress, reconstruct_run_progress
from app.agent.provider import ModelProvider
from app.agent.runtime import RunLimits
from app.agent.service import execute_investigation
from app.models import AgentRun, RunEvent
from app.tools.context import ToolContext

logger = logging.getLogger("resolveops.agent.manager")


def _diagnostic_category(exc: Exception) -> str:
    category = getattr(exc, "diagnostic_category", "BACKGROUND_EXECUTION_FAILURE")
    if not isinstance(category, str) or not re.fullmatch(r"[A-Z0-9_]{1,64}", category):
        return "BACKGROUND_EXECUTION_FAILURE"
    return category


class InvestigationTaskManager:
    """Own in-process agent tasks. Production must run exactly one API worker."""

    def __init__(
        self,
        factory: sessionmaker[Session],
        provider_factory: Callable[[], ModelProvider],
        readonly_database_url: str,
        limits: RunLimits,
        readonly_database_role: str | None = None,
    ) -> None:
        self.factory = factory
        self.provider_factory = provider_factory
        self.readonly_database_url = readonly_database_url
        self.readonly_database_role = readonly_database_role
        self.limits = limits
        self._tasks: dict[UUID, asyncio.Task[None]] = {}
        self._shutdown_runs: set[UUID] = set()

    def start(
        self,
        *,
        run_id: UUID,
        session_id: UUID,
        case_id: UUID,
        evidence_version: int,
        objective: str,
    ) -> None:
        if run_id in self._tasks:
            raise RuntimeError("investigation task is already registered")

        async def runner() -> None:
            try:
                await execute_investigation(
                    context=ToolContext(session_id=session_id, case_id=case_id),
                    evidence_version=evidence_version,
                    objective=objective,
                    provider=self.provider_factory(),
                    database_factory=self.factory,
                    readonly_database_url=self.readonly_database_url,
                    readonly_database_role=self.readonly_database_role,
                    limits=self.limits,
                    run_id=run_id,
                    existing_run=True,
                    cancellation_check=lambda: self._cancellation_requested(run_id),
                )
            except asyncio.CancelledError:
                if run_id in self._shutdown_runs:
                    self._mark_interrupted(run_id, session_id, "PROCESS_SHUTDOWN")
                else:
                    self._mark_cancelled(run_id, session_id)
            except Exception as exc:
                if self._cancellation_requested(run_id):
                    self._mark_cancelled(run_id, session_id)
                else:
                    logger.error(
                        "investigation.background_failed",
                        extra={
                            "investigation_id": str(run_id),
                            "session_id": str(session_id),
                            "case_id": str(case_id),
                            "terminal_category": _diagnostic_category(exc),
                        },
                    )
                    self._mark_failed(run_id, session_id)

        task = asyncio.create_task(runner(), name=f"resolveops-run-{run_id}")
        self._tasks[run_id] = task
        task.add_done_callback(lambda _task: self._tasks.pop(run_id, None))

    def cancel(self, run_id: UUID) -> bool:
        task = self._tasks.get(run_id)
        if task is None or task.done():
            return False
        task.cancel()
        return True

    async def shutdown(self) -> None:
        entries = list(self._tasks.items())
        self._shutdown_runs.update(run_id for run_id, _task in entries)
        for _run_id, task in entries:
            task.cancel()
        if entries:
            await asyncio.gather(*(task for _run_id, task in entries), return_exceptions=True)

    def recover_interrupted(self) -> int:
        with self.factory.begin() as db:
            runs = db.scalars(
                select(AgentRun)
                .where(AgentRun.status.in_({"QUEUED", "RUNNING", "CANCEL_REQUESTED"}))
                .with_for_update()
            ).all()
            for run in runs:
                run.status = "INTERRUPTED"
                run.completed_at = datetime.now(UTC)
                sequence = max(
                    (
                        event.sequence
                        for event in db.scalars(
                            select(RunEvent).where(RunEvent.run_id == run.id)
                        ).all()
                    ),
                    default=0,
                )
                db.add(
                    RunEvent(
                        session_id=run.session_id,
                        run_id=run.id,
                        sequence=sequence + 1,
                        event_type="run.interrupted",
                        payload={"reason": "PROCESS_RESTART"},
                    )
                )
            return len(runs)

    def _cancellation_requested(self, run_id: UUID) -> bool:
        with self.factory() as db:
            return bool(
                db.scalar(select(AgentRun.cancellation_requested).where(AgentRun.id == run_id))
            )

    def _mark_failed(self, run_id: UUID, session_id: UUID) -> None:
        with self.factory.begin() as db:
            run = db.scalar(
                select(AgentRun)
                .where(AgentRun.id == run_id, AgentRun.session_id == session_id)
                .with_for_update()
            )
            if run is None or run.status in {"CANCELLED", "COMPLETED", "AWAITING_APPROVAL"}:
                return
            run.status = "FAILED"
            run.completed_at = datetime.now(UTC)
            sequence = (
                db.scalar(
                    select(RunEvent.sequence)
                    .where(RunEvent.run_id == run_id)
                    .order_by(RunEvent.sequence.desc())
                    .limit(1)
                )
                or 0
            )
            db.add(
                RunEvent(
                    session_id=session_id,
                    run_id=run_id,
                    sequence=sequence + 1,
                    event_type="run.failed",
                    payload={"reason": "BACKGROUND_EXECUTION_FAILURE"},
                )
            )

    def _mark_cancelled(self, run_id: UUID, session_id: UUID) -> None:
        with self.factory.begin() as db:
            run = db.scalar(
                select(AgentRun)
                .where(AgentRun.id == run_id, AgentRun.session_id == session_id)
                .with_for_update()
            )
            if run is None or run.status in {"CANCELLED", "COMPLETED", "AWAITING_APPROVAL"}:
                return
            run.status = "CANCELLED"
            run.cancellation_requested = True
            run.completed_at = datetime.now(UTC)
            apply_reconstructed_progress(
                run,
                reconstruct_run_progress(db, run_id=run_id, session_id=session_id),
                terminal_reason="CANCELLED_BY_USER",
            )
            sequence = (
                db.scalar(
                    select(RunEvent.sequence)
                    .where(RunEvent.run_id == run_id)
                    .order_by(RunEvent.sequence.desc())
                    .limit(1)
                )
                or 0
            )
            db.add(
                RunEvent(
                    session_id=session_id,
                    run_id=run_id,
                    sequence=sequence + 1,
                    event_type="run.cancelled",
                    payload={"reason": "CANCELLED_BY_USER"},
                )
            )

    def _mark_interrupted(self, run_id: UUID, session_id: UUID, reason: str) -> None:
        with self.factory.begin() as db:
            run = db.scalar(
                select(AgentRun)
                .where(AgentRun.id == run_id, AgentRun.session_id == session_id)
                .with_for_update()
            )
            if run is None or run.status in {"CANCELLED", "COMPLETED", "AWAITING_APPROVAL"}:
                return
            run.status = "INTERRUPTED"
            run.completed_at = datetime.now(UTC)
            sequence = (
                db.scalar(
                    select(RunEvent.sequence)
                    .where(RunEvent.run_id == run_id)
                    .order_by(RunEvent.sequence.desc())
                    .limit(1)
                )
                or 0
            )
            db.add(
                RunEvent(
                    session_id=session_id,
                    run_id=run_id,
                    sequence=sequence + 1,
                    event_type="run.interrupted",
                    payload={"reason": reason},
                )
            )
