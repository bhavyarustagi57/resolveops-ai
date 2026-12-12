from collections.abc import Callable
from uuid import UUID, uuid4

from sqlalchemy.orm import Session, sessionmaker

from app.agent.mcp_client import ScopedMCPClient
from app.agent.persistence import DatabaseEventSink
from app.agent.provider import ModelProvider
from app.agent.runtime import AgentState, InvestigationAgent, RunLimits
from app.tools.context import ToolContext


async def execute_investigation(
    *,
    context: ToolContext,
    evidence_version: int,
    objective: str,
    provider: ModelProvider,
    database_factory: sessionmaker[Session],
    readonly_database_url: str,
    readonly_database_role: str | None = None,
    limits: RunLimits | None = None,
    run_id: UUID | None = None,
    existing_run: bool = False,
    cancellation_check: Callable[[], bool] | None = None,
) -> AgentState:
    run_id = run_id or uuid4()
    sink = DatabaseEventSink(
        database_factory,
        run_id=run_id,
        session_id=context.session_id,
        case_id=context.case_id,
        evidence_version=evidence_version,
        model_id=provider.model_id,
        create_run=not existing_run,
    )
    async with ScopedMCPClient(
        context,
        readonly_database_url,
        expected_database_role=readonly_database_role,
    ) as mcp_client:
        agent = InvestigationAgent(
            provider,
            mcp_client,
            limits=limits or RunLimits(),
            events=sink,
            run_id=UUID(str(run_id)),
            cancellation_check=cancellation_check,
        )
        state = await agent.run(context, objective)
    sink.finalize(state)
    return state
