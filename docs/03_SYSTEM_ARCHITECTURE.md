# System architecture

ResolveOps AI is a modular monolith deployed as one Docker web service with PostgreSQL as its
durable store. FastAPI serves both the versioned API and compiled React application in production.
The investigation agent runs in the API process, while every investigation owns a private MCP
subprocess connected over standard input/output (stdio).

## Deployed topology

```mermaid
flowchart TB
  Browser["Browser: React and TypeScript"]
  Render["Render Docker web service\nFastAPI + one investigation manager"]
  Agent["LangGraph investigation agent"]
  Gemini["Gemini API"]
  MCP["Private MCP stdio subprocess\none per investigation"]
  DB[("Render PostgreSQL\napplication role + restricted MCP role")]

  Browser <-->|"HTTPS JSON and persisted SSE"| Render
  Render --> Agent
  Agent <-->|"Native tool calls / constrained output"| Gemini
  Agent <-->|"Official MCP protocol over stdio"| MCP
  MCP -->|"read-only transaction + session RLS"| DB
  Render -->|"migrations, sessions, runs, decisions, actions, audit"| DB
```

There is no public MCP port, Redis service or separate worker. Render's load balancer is the only
public ingress. Development replaces the Render service with Vite on port 5173, FastAPI on 8001 and
the dedicated Compose PostgreSQL service on host port 5433.

## Frontend and API interaction

The browser creates an isolated synthetic session with `POST /api/v1/sessions`; FastAPI returns a
signed HttpOnly cookie. React loads the dashboard, case records, investigation history and audit
events through `/api/v1`. Starting, stopping, deciding and executing are ordinary authenticated HTTP
requests with CSRF/Origin enforcement. Investigation progress uses a one-way SSE stream.

```mermaid
sequenceDiagram
  participant UI as React workspace
  participant API as FastAPI
  participant DB as PostgreSQL
  UI->>API: POST /api/v1/sessions
  API->>DB: Clone eight cases into one session
  API-->>UI: 201 + signed HttpOnly cookie
  UI->>API: POST /api/v1/cases/{case_id}/investigations
  API->>DB: Persist QUEUED run
  API-->>UI: 202 + run identifier
  UI->>API: GET /api/v1/investigations/{run_id}/events
  API-->>UI: Numbered persisted SSE events
  UI->>API: POST /api/v1/proposals/{proposal_id}/decisions
  API->>DB: Lock and record APPROVE or REJECT
  UI->>API: POST /api/v1/proposals/{proposal_id}/execution
  API->>DB: Revalidate, mutate synthetic row, write audit atomically
```

The current cancellation route is
`POST /api/v1/investigations/{run_id}/cancellation`. The prior unversioned `runs`, `cancel` and
`action-proposals` paths were design-stage names and are not current endpoints.

## Agent lifecycle

`InvestigationTaskManager` owns async tasks in one Uvicorn worker. `InvestigationAgent` implements a
typed LangGraph state machine; the model selects tools, but the graph controls budgets and
termination.

```mermaid
flowchart TD
  Q["QUEUED"] --> R["RUNNING"]
  R --> M["Gemini model turn"]
  M -->|"native MCP tool calls"| T["Validate schemas and call private MCP"]
  T --> M
  M -->|"evidence gathering complete"| F["Schema-constrained finalization"]
  F --> V["Evidence, material coverage, finance and action validation"]
  V -->|"valid, no action"| C["COMPLETED"]
  V -->|"valid proposal"| A["AWAITING_APPROVAL"]
  V -->|"invalid, repair unused"| P["One schema-constrained repair"]
  P --> V
  V -->|"invalid again"| X["FAILED"]
  R -->|"stop accepted"| Z["CANCELLED"]
  R -->|"process interruption"| I["INTERRUPTED"]
```

The provider receives the discovered tool schemas. There are no production mappings from `RO-xx`
labels to tool names. A compact finalization context contains retrieved evidence, deterministic
financial claims, active material categories and supported actions; it excludes conversational
history and untrusted note bodies.

## Private MCP and database boundaries

`ScopedMCPClient` launches `backend/app/mcp_server.py` with a minimal environment containing the
server-owned session/case scope, expected database role and restricted database URL. Credentials are
not command arguments. The child does not inherit provider or cookie-signing secrets.

The production role `resolveops_mcp_runtime` is independently SQL-created with LOGIN, NOINHERIT,
default read-only transactions, no memberships and narrow SELECT grants. Runtime startup validates
authenticated identity, effective identity, privileges, ownership and RLS configuration. Every MCP
transaction sets the session scope locally; an empty or different scope cannot read another
session's evidence.

This boundary is intentionally private because MCP is an internal tool protocol, not evaluator
authentication. Exposing it over HTTP would add another public security surface without helping the
single-service demonstration.

## Structured output and repair

The model's constrained JSON is parsed into `InvestigationOutput`. Server validators then check:

1. every evidence reference was actually returned by a tool;
2. every deterministic material exception has a supported finding;
3. unsupported material findings are rejected;
4. exact Decimal component/total semantics and currency agree;
5. unquantified receipt or bank risk remains unquantified; and
6. the proposed action is supported by deterministic evidence.

One bounded repair receives only allowlisted validation categories and the same evidence-derived
contract. A second invalid output terminates without findings or proposal.

## Streaming, cancellation and persistence

Events are inserted in PostgreSQL before delivery. The SSE endpoint replays after `Last-Event-ID`
or `after`, then tails new events with heartbeats. Refreshing or reconnecting never starts another
run. The interface streams lifecycle facts—not private model reasoning or provider token chunks.

Cancellation persists intent before signalling the task. The agent checks cancellation around model
and tool work, closes the provider and MCP subprocess, invalidates pending proposals and reconstructs
known metrics from durable events. Completed provider usage is retained; interrupted unknown usage
is marked partial rather than fabricated.

## Human authorization

The model can propose only `HOLD_INVOICE`, `FLAG_DUPLICATE`, `CREATE_REVIEW_TASK`, an evidence
request or no action. The backend binds a proposal to session, case, run, evidence version, expiry
and SHA-256 digest. Approval/rejection locks the relevant rows. Execution is a separate request that
revalidates all conditions, applies one supported synthetic change and records before/after audit in
one transaction. Repeated execution returns the existing result without another mutation.

## Deployment and scaling trade-offs

One Docker image simplifies free-tier deployment and same-origin security. The cost is that active
task ownership is process-local, so production requires exactly one Uvicorn worker. PostgreSQL
persists runs, events, admission counts and actions, but it is not a durable distributed task queue.
Horizontal scale would require an external worker/queue owner and a revised cancellation protocol.

See [LangGraph architecture](17_LANGGRAPH_AGENT_ARCHITECTURE.md),
[MCP integration](18_MCP_INTEGRATION_GUIDE.md),
[human approval](23_HUMAN_APPROVAL_AND_EXECUTION.md) and
[architecture decisions](decisions/README.md).
