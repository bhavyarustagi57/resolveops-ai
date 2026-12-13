import asyncio
import logging

import pytest
from app.agent import manager as manager_module
from app.agent.manager import InvestigationTaskManager
from app.agent.mcp_client import MCPProtocolError
from app.agent.runtime import RunLimits
from app.models import AgentRun, InvestigationCase, RunEvent
from app.seed import create_demo_session
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

pytestmark = pytest.mark.integration


@pytest.mark.anyio
async def test_background_failure_logs_only_sanitized_diagnostic_category(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    demo_session, _ = create_demo_session(db_session)
    case = db_session.scalar(
        select(InvestigationCase).where(
            InvestigationCase.session_id == demo_session.id,
            InvestigationCase.label == "RO-01",
        )
    )
    assert case is not None
    run = AgentRun(
        session_id=demo_session.id,
        case_id=case.id,
        base_evidence_version=case.evidence_version,
        status="QUEUED",
        model_id="controlled",
    )
    db_session.add(run)
    db_session.commit()

    async def fail_before_agent_run(**_kwargs: object) -> None:
        raise MCPProtocolError(
            "postgresql://runtime:synthetic-secret@example.invalid/database",
            diagnostic_category="MCP_SUBPROCESS_INITIALIZATION_FAILURE",
        )

    monkeypatch.setattr(manager_module, "execute_investigation", fail_before_agent_run)
    factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)
    manager = InvestigationTaskManager(factory, lambda: object(), "unused", RunLimits())  # type: ignore[arg-type,return-value]

    with caplog.at_level(logging.ERROR, logger="resolveops.agent.manager"):
        manager.start(
            run_id=run.id,
            session_id=demo_session.id,
            case_id=case.id,
            evidence_version=case.evidence_version,
            objective="sanitized failure test",
        )
        await asyncio.gather(manager._tasks[run.id], return_exceptions=True)

    record = next(
        item for item in caplog.records if item.message == "investigation.background_failed"
    )
    assert record.terminal_category == "MCP_SUBPROCESS_INITIALIZATION_FAILURE"
    assert "synthetic-secret" not in caplog.text
    assert "postgresql://" not in caplog.text


@pytest.mark.anyio
async def test_task_cancellation_is_persisted_as_cancelled(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    demo_session, _ = create_demo_session(db_session)
    case = db_session.scalar(
        select(InvestigationCase).where(
            InvestigationCase.session_id == demo_session.id,
            InvestigationCase.label == "RO-01",
        )
    )
    assert case is not None
    run = AgentRun(
        session_id=demo_session.id,
        case_id=case.id,
        base_evidence_version=case.evidence_version,
        status="QUEUED",
        model_id="controlled",
    )
    db_session.add(run)
    db_session.commit()

    entered = asyncio.Event()

    async def wait_until_cancelled(**_kwargs: object) -> None:
        with factory.begin() as event_db:
            event_db.add_all(
                [
                    RunEvent(
                        session_id=demo_session.id,
                        run_id=run.id,
                        sequence=1,
                        event_type="model.call.started",
                        payload={"call": 1},
                    ),
                    RunEvent(
                        session_id=demo_session.id,
                        run_id=run.id,
                        sequence=2,
                        event_type="model.call.completed",
                        payload={
                            "call": 1,
                            "latencyMs": 125,
                            "usage": {"totalTokens": 240},
                            "providerAttempts": 1,
                            "providerRetries": 0,
                            "usageComplete": True,
                        },
                    ),
                    *[
                        RunEvent(
                            session_id=demo_session.id,
                            run_id=run.id,
                            sequence=index + 2,
                            event_type="mcp.call.completed",
                            payload={
                                "call": index,
                                "tool": f"tool-{index}",
                                "status": "SUCCESS",
                                "durationMs": 10,
                            },
                        )
                        for index in range(1, 8)
                    ],
                    RunEvent(
                        session_id=demo_session.id,
                        run_id=run.id,
                        sequence=10,
                        event_type="model.call.started",
                        payload={"call": 2},
                    ),
                ]
            )
        entered.set()
        try:
            await asyncio.Future()
        except asyncio.CancelledError as exc:
            raise RuntimeError("simulated provider cleanup failure") from exc

    monkeypatch.setattr(manager_module, "execute_investigation", wait_until_cancelled)
    factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)
    manager = InvestigationTaskManager(
        factory,
        provider_factory=lambda: object(),  # type: ignore[arg-type,return-value]
        readonly_database_url="unused-by-controlled-test",
        limits=RunLimits(),
    )
    manager.start(
        run_id=run.id,
        session_id=demo_session.id,
        case_id=case.id,
        evidence_version=case.evidence_version,
        objective="controlled cancellation",
    )
    await entered.wait()
    task = manager._tasks[run.id]
    with factory.begin() as cancellation_db:
        persisted = cancellation_db.get(AgentRun, run.id)
        assert persisted is not None
        persisted.cancellation_requested = True
        persisted.status = "CANCEL_REQUESTED"
    assert manager.cancel(run.id) is True
    await asyncio.gather(task, return_exceptions=True)

    db_session.expire_all()
    persisted = db_session.get(AgentRun, run.id)
    event = db_session.scalar(
        select(RunEvent).where(
            RunEvent.run_id == run.id,
            RunEvent.event_type == "run.cancelled",
        )
    )
    assert persisted is not None
    assert persisted.status == "CANCELLED"
    assert persisted.cancellation_requested is True
    assert persisted.completed_at is not None
    assert persisted.model_calls == 2
    assert persisted.tool_calls == 7
    assert persisted.usage == {
        "reportedTokens": None,
        "knownReportedTokens": 240,
        "reportedUsageComplete": False,
        "providerAttempts": 1,
        "providerRetries": 0,
        "modelLatencyMs": 125,
        "toolLatencyMs": 70,
        "terminalReason": "CANCELLED_BY_USER",
    }
    assert event is not None
    assert event.payload == {"reason": "CANCELLED_BY_USER"}


@pytest.mark.anyio
async def test_queued_cancellation_persists_zero_complete_usage_without_fabrication(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    demo_session, _ = create_demo_session(db_session)
    case = db_session.scalar(
        select(InvestigationCase).where(
            InvestigationCase.session_id == demo_session.id,
            InvestigationCase.label == "RO-01",
        )
    )
    assert case is not None
    run = AgentRun(
        session_id=demo_session.id,
        case_id=case.id,
        base_evidence_version=case.evidence_version,
        status="QUEUED",
        model_id="controlled",
    )
    db_session.add(run)
    db_session.commit()
    entered = asyncio.Event()

    async def wait_until_cancelled(**_kwargs: object) -> None:
        entered.set()
        await asyncio.Future()

    monkeypatch.setattr(manager_module, "execute_investigation", wait_until_cancelled)
    factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)
    manager = InvestigationTaskManager(factory, lambda: object(), "unused", RunLimits())  # type: ignore[arg-type,return-value]
    manager.start(
        run_id=run.id,
        session_id=demo_session.id,
        case_id=case.id,
        evidence_version=case.evidence_version,
        objective="queued cancellation",
    )
    await entered.wait()
    with factory.begin() as cancellation_db:
        persisted = cancellation_db.get(AgentRun, run.id)
        assert persisted is not None
        persisted.cancellation_requested = True
        persisted.status = "CANCEL_REQUESTED"
    assert manager.cancel(run.id) is True
    await asyncio.gather(manager._tasks[run.id], return_exceptions=True)

    db_session.expire_all()
    persisted = db_session.get(AgentRun, run.id)
    assert persisted is not None
    assert persisted.model_calls == 0
    assert persisted.tool_calls == 0
    assert persisted.usage == {
        "reportedTokens": 0,
        "knownReportedTokens": 0,
        "reportedUsageComplete": True,
        "providerAttempts": 0,
        "providerRetries": 0,
        "modelLatencyMs": 0,
        "toolLatencyMs": 0,
        "terminalReason": "CANCELLED_BY_USER",
    }


@pytest.mark.anyio
async def test_process_shutdown_is_persisted_as_interrupted(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    demo_session, _ = create_demo_session(db_session)
    case = db_session.scalar(
        select(InvestigationCase).where(
            InvestigationCase.session_id == demo_session.id,
            InvestigationCase.label == "RO-01",
        )
    )
    assert case is not None
    run = AgentRun(
        session_id=demo_session.id,
        case_id=case.id,
        base_evidence_version=case.evidence_version,
        status="QUEUED",
        model_id="controlled",
    )
    db_session.add(run)
    db_session.commit()
    entered = asyncio.Event()

    async def wait_forever(**_kwargs: object) -> None:
        entered.set()
        await asyncio.Future()

    monkeypatch.setattr(manager_module, "execute_investigation", wait_forever)
    factory = sessionmaker(bind=db_session.get_bind(), expire_on_commit=False)
    manager = InvestigationTaskManager(factory, lambda: object(), "unused", RunLimits())  # type: ignore[arg-type,return-value]
    manager.start(
        run_id=run.id,
        session_id=demo_session.id,
        case_id=case.id,
        evidence_version=case.evidence_version,
        objective="shutdown test",
    )
    await entered.wait()

    await manager.shutdown()

    db_session.expire_all()
    persisted = db_session.get(AgentRun, run.id)
    event = db_session.scalar(
        select(RunEvent).where(RunEvent.run_id == run.id, RunEvent.event_type == "run.interrupted")
    )
    assert persisted is not None and persisted.status == "INTERRUPTED"
    assert persisted.cancellation_requested is False
    assert event is not None and event.payload == {"reason": "PROCESS_SHUTDOWN"}
