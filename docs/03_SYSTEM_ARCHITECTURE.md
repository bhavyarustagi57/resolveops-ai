# System architecture

A modular monolith puts the application behind one public origin and one release. The browser uses React/TypeScript, and FastAPI serves the API and the built browser files in production. SQLAlchemy maps Python objects to PostgreSQL tables and Alembic applies versioned database changes. Use Pydantic to validate data contracts. A separate local MCP subprocess runs within the same release and container, communicating over standard input/output (stdio). Keep the subprocess off the network.

```mermaid
flowchart TD
  UI["React operations workspace"] -->|"HTTP commands and reads"| API["FastAPI session and case API"]
  API -->|"Server-Sent Events"| UI
  API --> RUN["LangGraph investigator"]
  RUN <-->|"Native tool requests and results"| LLM["Configured model API"]
  RUN --> CLIENT["MCP client"]
  CLIENT <-->|"stdio protocol"| MCP["Read-only MCP server"]
  MCP --> DB["PostgreSQL business records and policies"]
  UI -->|"Review decision"| API
  API --> GATE["Approval service"]
  GATE -->|"Atomic write and audit"| DB
  RUN --> EVENTS["Run events and metrics"]
  EVENTS --> DB
  API -->|"Stop request"| RUN
  API -->|"Replay events"| DB
```

## Requests and events

- Resolve identity from a signed opaque browser session mapped to a database row. Use HttpOnly, SameSite and Secure cookies on HTTPS. Validate origins on mutations. The server stamps the case and session context, and queries require both context and target IDs.
- Start with POST /api/cases/{case_id}/runs, returning a run ID. GET /api/runs/{run_id}/events delivers Server-Sent Events (SSE), a one-way HTTP stream. The browser uses separate HTTP requests for edits; POST /api/runs/{run_id}/cancel requests cancellation. Approval and rejection go through POST /api/action-proposals/{proposal_id}/decision.
- Persist numbered events before yielding them, using a short query to recover from Last-Event-ID. Keep a consistent envelope with schema version, run ID, sequence, UTC timestamp, type and typed payload. Emit run.started, model.completed, tool.started, tool.completed, tool.failed, finding.validated, approval.requested and one run.terminal outcome. Use idle keepalive comments and close when caught up after a terminal event. Stream factual progress and validated findings as ready, as well as final run status. Keep model deliberation private.
- Persist stop intent before signalling the task. Check the flag before and after model and tool work and before saving final results. Cancel in-flight requests where supported, discard late results, and record known usage. The database transition decides whether completion or cancellation wins; stop after completion returns the existing terminal state. A dropped browser stream may reconnect without restarting the run.
- Keep one app worker, a bounded run pool, and one scoped MCP client/subprocess per active run to avoid carrying session context across runs. Each subprocess receives a server-created scope and a read-only database credential. It gets an explicit environment allowlist excluding model keys and session secrets. Clean up on completion, cancellation or startup recovery.
- Commit terminal findings, optional proposal and terminal event atomically. Use per-run event sequences, measured model/tool durations and provider-reported usage with unknown recorded distinctly. Use structured logs with IDs and error codes. Retain detailed sanitized events within the demo session retention window.

## Planned paths

| Path | Responsibility |
| --- | --- |
| backend/app/api | Session, case, run, SSE and decision routes |
| backend/app/domain and backend/app/db | Reconciliation, case/approval services, repositories and migrations |
| backend/app/agent | Graph, provider adapters, budgets, contracts and event writing |
| backend/app/mcp_server | Protocol tools, scoped evidence access and policy retrieval |
| frontend/src | Queue, investigator UI, event consumer and reviewer controls |
| tests | Cross-boundary, evaluation and browser test suites |
| docs | Architecture, acceptance, release and engineering evidence |

This places validation and authorization close to the data. A separate API origin, worker queue or Redis event bus would make scaling easier, but would introduce additional communications and deployment steps. The single-worker task registry must be paired with persisted state and restart recovery. It is a deployment constraint until a durable worker design is justified.

## Phase 3 implemented boundary

Prompt 5 implements the planned paths as a single-worker local service. `EventSourceResponse`
replays numbered PostgreSQL events and then tails them with 15-second comment heartbeats. The
in-process task manager owns cancellation; startup converts abandoned active states to
`INTERRUPTED`. Approval and execution use row locks, canonical proposal digests, evidence versions,
expiry, idempotency keys, session scope, origin/CSRF guards, and an atomic before/after audit event.
The Vite development server proxies the browser's same-origin `/api` requests to FastAPI.

Gemini currently returns complete turns rather than provider token chunks. Streaming is genuine at
model, tool, MCP, validation, and terminal boundaries; the UI never simulates tokens.

- [FastAPI static files](https://fastapi.tiangolo.com/tutorial/static-files/)
- [LangGraph graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
