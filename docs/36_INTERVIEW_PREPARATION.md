# Technical interview preparation

These answers describe the current repository and its limitations. They are study material, not a
script to recite without understanding.

## A. Project overview and business problem

### 1. What problem does ResolveOps AI solve?

It investigates procurement exceptions spread across invoices, purchase orders, receipts,
payments, suppliers and policies. For RO-01 it identifies that 100 laptops were invoiced but only 90
were received. The workflow reduces manual evidence gathering while retaining deterministic money
and human control. See `backend/app/seed.py` and `docs/11_SYNTHETIC_DATASET_REFERENCE.md`.

### 2. Why are conventional manual workflows insufficient?

A reviewer must locate related records, compare fields, calculate exposure, interpret policy and
record a defensible decision. That is slow and can be inconsistent. ResolveOps automates evidence
collection and explanation, but deliberately keeps financial rules and authorization outside the
model. See `docs/02_PRODUCT_SPECIFICATION.md`.

### 3. Why is this agentic AI rather than a chatbot?

A chatbot mainly answers from a prompt. Here the model iteratively chooses native tools based on
results, can request more evidence and then produces a constrained output. LangGraph controls the
loop and limits. Real RO-01 and RO-08 traces used different evidence paths. See
`backend/app/agent/runtime.py`.

### 4. What are the eight supported scenarios?

Quantity, duplicate-payment, price, missing receipt, bank mismatch, clean match, combined quantity
and price, and prompt-injection resistance. They are deliberately small synthetic cases, not a claim
of complete procurement coverage. See `docs/11_SYNTHETIC_DATASET_REFERENCE.md`.

### 5. What is the main design principle?

Let the model choose how to investigate, but let trusted code decide what data it may see, which
claims are supported, what money is correct and whether an action is authorized. RO-08 demonstrates
that supplier text cannot grant authority. See `docs/21_AGENT_SECURITY_BOUNDARIES.md`.

## B. Backend architecture and API design

### 6. Why FastAPI?

FastAPI gives typed Pydantic contracts, dependency-based session/database scope, async SSE support
and development OpenAPI documentation. It fits the Python agent/MCP stack. The limitation is that
long-running task ownership still needs explicit management. See `backend/app/main.py`.

### 7. Why a modular monolith?

One service keeps the browser, API, agent and static assets behind one origin and one deployment.
That reduces CORS and operational complexity for the assignment. It also means active tasks are
process-local and production must use one worker. See `docs/03_SYSTEM_ARCHITECTURE.md`.

### 8. How is the API versioned?

Business endpoints use `/api/v1`; health and readiness remain `/health` and `/ready`. For example,
an investigation starts at `POST /api/v1/cases/{case_id}/investigations`. See
`backend/app/api/routes.py` and `backend/app/api/investigations.py`.

### 9. What is the difference between health and readiness?

`/health` proves the process can respond. `/ready` also runs `SELECT 1`, proving PostgreSQL is
reachable. A process can be healthy but not ready when the database is unavailable. See
`backend/app/api/routes.py`.

### 10. How are API errors represented?

Expected failures use a stable JSON error code/message and HTTP status. Validation errors expose
safe field locations/messages; unexpected errors return generic `INTERNAL_ERROR`. Logs use request
IDs and allowlisted fields rather than raw secrets. See `backend/app/errors.py` and
`backend/app/main.py`.

## C. PostgreSQL, SQLAlchemy, migrations and financial data

### 11. Why PostgreSQL instead of a document database?

Procurement records are relational and actions require foreign keys, row locks, exact transactions
and audit consistency. PostgreSQL also provides numeric types, advisory locks and RLS. A document
store would move these relationships and guarantees into application code. See `docs/04_DATABASE_DESIGN.md`.

### 12. What do SQLAlchemy and Alembic do?

SQLAlchemy maps typed Python models and transaction sessions to PostgreSQL. Alembic versions schema,
constraint, grant and RLS changes. The current head is `9c42a6d1e8f0`. See `backend/app/models.py`
and `backend/migrations/versions`.

### 13. Why use Decimal instead of float?

Binary floating point cannot exactly represent many currency decimals. `Decimal` preserves exact
amounts and scale. RO-07 must produce exactly 60,800 + 25,200 = 86,000 without a rounding surprise.
See `backend/app/services/reconciliation.py`.

### 14. How is test data isolated from development data?

Integration tests require `TEST_DATABASE_URL` to end in `resolveops_test` before cleanup. Compose
creates that database separately. This prevents tests from truncating the development database or
touching AgentScope. See `tests/integration/conftest.py`.

### 15. What is row-level security?

RLS is a PostgreSQL policy that filters rows inside the database. MCP transactions set the current
demo-session ID locally; without it the restricted role sees no session-owned rows. It is defense in
depth, not a replacement for API authentication. See migration `9c42a6d1e8f0`.

## D. Gemini, agentic AI, LangGraph and orchestration

### 16. How is tool selection performed?

The provider receives schemas discovered from MCP. Gemini returns native function-call requests;
the runtime validates and dispatches them. Production code has no RO-label-to-tool lookup table.
See `backend/app/agent/provider.py` and `backend/app/agent/runtime.py`.

### 17. Why LangGraph?

It makes model, tool and finalization transitions explicit and testable while preserving model tool
choice. A custom loop could work, but LangGraph provides clear conditional edges and typed state.
Persistence and authorization still remain application responsibilities. See
`docs/17_LANGGRAPH_AGENT_ARCHITECTURE.md`.

### 18. What state does the agent keep?

Trusted scope, objective, bounded messages, tool requests/results, evidence references, exact
claims, supported actions, counters, timings, validated output and terminal reason. Private chain of
thought is neither requested nor persisted. See `AgentState` in `backend/app/agent/runtime.py`.

### 19. Does the LLM calculate authoritative financial amounts?

No. Tools and reconciliation services calculate exact typed claims. The model may explain them, but
the validator rejects a different amount. RO-07 rejects assigning the INR 86,000 total to the INR
60,800 quantity component. See `backend/app/agent/contracts.py`.

### 20. What happens if Gemini returns malformed output?

Schema or deterministic validation fails. One constrained repair receives sanitized categories and
the same evidence-derived contract. If repair is also invalid, the investigation fails with no
validated findings or proposal. See `backend/app/agent/validation_feedback.py`.

### 21. Why not use unlimited repair attempts?

Repeated repair can spend quota and still produce unsupported claims. One attempt handles ordinary
format/completeness errors while keeping cost and latency bounded. Failed production attempts remain
visible evidence. See `RunLimits` and finalization tests.

## E. MCP architecture, tools and security boundaries

### 22. Why is MCP genuinely implemented rather than simulated?

The parent starts an official MCP SDK server over stdio, performs initialization and `tools/list`,
then sends protocol calls and validates structured results. Deterministic doubles exist only in
tests/evaluation. See `backend/app/agent/mcp_client.py` and `backend/app/mcp_server.py`.

### 23. Why private stdio instead of a public MCP server?

MCP is an internal tool boundary for one web service. Stdio avoids another network listener and lets
the parent create a fresh scoped child per investigation. Public MCP would need separate
authentication, tenancy and deployment. See `docs/18_MCP_INTEGRATION_GUIDE.md`.

### 24. Can an MCP tool modify procurement records?

No. The registry exposes only read/analysis operations. The runtime role is read-only and the MCP
server has no action tool. Synthetic mutations go through separate backend action services after
human authorization. See `backend/app/tools/registry.py`.

### 25. How are MCP inputs and outputs secured?

Names and arguments are checked against discovered schemas before a call; structured output is
checked afterward. The tool context is server-created, result size is bounded and unknown names are
rejected. See `backend/app/agent/mcp_client.py`.

### 26. What was learned from the production MCP credential incident?

The first Render-managed rotation user authenticated as MCP but inherited the administrator role.
The service was suspended and replaced with an independent SQL role that cannot inherit or assume
admin privileges. Startup now fails closed on identity/privilege mismatch. See the development
journal and `backend/app/database_security.py`.

## F. Frontend, React, TypeScript and SSE

### 27. Why React and TypeScript?

The workspace has related queue, records, timeline, findings, decision and audit states. React
composes these views, while TypeScript catches API/state mismatches. The trade-off is a separate
frontend build and client-state complexity. See `frontend/src/App.tsx`.

### 28. Why SSE instead of WebSockets?

Progress is one-way from server to browser; commands remain HTTP. SSE supplies browser reconnect and
event IDs with less protocol complexity. It is lifecycle-event streaming, not token streaming. See
`frontend/src/useWorkspace.ts` and `backend/app/api/investigations.py`.

### 29. How does reconnect avoid duplicate events?

Events have monotonic sequence numbers persisted before delivery. The browser reconnects after its
last sequence, sorts and de-duplicates. Reloading history does not start another investigation. See
`frontend/src/state.ts`.

### 30. How does the UI avoid stale case responses?

The workspace hook uses a monotonic selection generation. A slow response for a previous case is
discarded instead of overwriting the current selection. See `frontend/src/useWorkspace.ts` and its
race regression.

### 31. How are expired proposals displayed consistently?

Shared lifecycle helpers compute effective state only when deadline metadata is available. Pending
or approved actionable proposals can become expired; executed, rejected and cancelled states keep
terminal precedence. See `frontend/src/lifecycle.ts`.

## G. Financial reconciliation, evidence and validation

### 32. How is quantity exposure calculated?

For supported lines, the excess invoiced quantity is multiplied by the agreed purchase-order price.
RO-01 has 10 excess laptops × INR 50,000 = INR 500,000. Negative exposure is never reported. See
`backend/app/services/reconciliation.py`.

### 33. How is price exposure calculated?

The price difference is applied to the supported quantity basis. RO-03 has 10 gloves × (INR 1,000 −
INR 900) = INR 1,000. See `docs/15_FINANCIAL_RECONCILIATION.md`.

### 34. How does RO-07 avoid double counting?

Quantity exposure is 8 missing drills × INR 7,600 = INR 60,800. Price exposure is 42 received drills
× INR 600 = INR 25,200. Their typed components sum once to INR 86,000. The validator rejects using
the total as an individual component. See `tests/unit/test_typed_financial_validation.py`.

### 35. How is duplicate-payment exposure different?

RO-02's INR 120,000 is a duplicate-payment risk supported by a paid historical invoice/payment. It
is displayed separately from reconciliation exposure and is not summed into quantity/price totals.
See `frontend/src/components/Results.tsx`.

### 36. What happens if the model fabricates a finding or evidence reference?

Material categories must be active for the deterministic tool evidence, and every evidence reference
must be retrieved. Unsupported categories or IDs fail validation. The eight negative evaluation
cases demonstrate safe rejection. See `backend/app/agent/contracts.py`.

## H. Authentication, authorization, approval and execution

### 37. How are browser sessions authenticated?

The server creates a strong opaque token, stores only a hash-derived identity and signs the cookie.
The cookie is HttpOnly and Secure in production. This is anonymous demo authentication, not an
employee identity system. See `backend/app/security.py`.

### 38. How are separate sessions isolated?

Every cloned business row has a session ID; repositories query with that ID. Foreign identifiers do
not grant access. MCP adds RLS. Owner tests observed separate eight-case datasets. See
`backend/app/repositories.py`.

### 39. Why is human approval insufficient by itself to execute an action?

Approval records intent but execution must recheck digest, expiry, evidence version, cancellation
and current state. Separating them prevents ambiguous approval-response recovery from replaying a
write. See `backend/app/services/actions.py`.

### 40. What happens when a proposal expires?

Decision and execution services reject it. The UI computes an effective expired lifecycle only for
actionable states; completed terminal states do not later become expired. See
`frontend/src/lifecycle.ts`.

### 41. How are replayed decisions/executions handled?

An idempotency key binds a decision. Execution locks rows and stores the result; repeating an
executed request returns the recorded outcome without another mutation or audit event. See
`execute_approved_proposal` in `backend/app/services/actions.py`.

## I. Reliability, cancellation, retries, observability and budgets

### 42. How do provider retries work?

A logical request has at most three attempts with nominal 2 and 4 second delays plus ±20% jitter.
Only selected 5xx errors retry; 400/401/403/429 and permanent failures stop. SDK retries are disabled
to avoid hidden duplication. See `backend/app/agent/provider.py`.

### 43. How does cancellation work?

The API persists cancellation intent, then signals the owned async task. The agent checks around
model/tool work, closes the provider and MCP child, invalidates pending proposals and stores a
terminal event. It is not an undo for an already committed action. See
`backend/app/agent/manager.py`.

### 44. What are cancellation metrics persistence rules?

Durable model/MCP completion events reconstruct known calls, retries, tokens and latency in normal
and fallback paths. Interrupted calls do not fabricate usage. This fixed F09 and passed production
retesting. See `backend/app/agent/persistence.py`.

### 45. What is the difference between model latency and total investigation duration?

Model latency measures provider request time. Total duration also includes queueing, MCP startup,
tools, validation, repair, persistence and UI delivery. The retained artifact reports model and tool
latency separately; it does not claim end-to-end timing. See
`docs/20_AGENT_EXECUTION_AND_OBSERVABILITY.md`.

### 46. Why are some token metrics partial or unavailable?

Gemini reports usage only after a completed request, and metadata may be absent. Completed known
usage is summed; an interrupted/unknown call makes completeness false. Displaying zero would be a
false claim. See `docs/29_RELIABILITY_AND_OBSERVABILITY.md`.

## J. Docker, Render, evaluation and trade-offs

### 47. How is the application deployed?

A multi-stage Docker build compiles React, installs locked Python dependencies and starts with
Alembic followed by one Uvicorn worker. Render hosts the web image and same-region PostgreSQL. See
`Dockerfile` and `docs/31_CLOUD_DEPLOYMENT_GUIDE.md`.

### 48. What does the evaluation framework prove?

It proves that eight versioned deterministic scenario outputs pass the production contracts and
eight plausible invalid outputs fail closed after one repair. It measures findings, money, evidence,
actions and authorization with explicit denominators. See `evaluations/offline.py`.

### 49. Why is the mock-provider result not live accuracy?

The scripted provider returns known fixture outputs, so it removes model variability and network
availability. It evaluates orchestration and validators, not Gemini's probability of producing a
correct response. Live traces and owner QA are reported separately. See
`docs/33_EVALUATION_FRAMEWORK.md`.

### 50. What remains before real-world adoption?

Organizational authentication/RBAC, production integrations, broader financial rules, durable
workers, backups/recovery, monitoring/spend controls, security review, privacy/compliance work and a
much larger representative evaluation remain future work. The disclosed synthetic Browser B
session was not explicitly revoked and its natural expiry was not independently verified. See
`docs/34_SECURITY_AND_LIMITATIONS.md`.

## Reusable explanation formats

### 30-second elevator pitch

ResolveOps AI is a synthetic procurement-exception workspace. Gemini chooses which real MCP tools to
use, while trusted backend code calculates money, validates evidence and restricts actions. A human
must approve a validated proposal and separately execute it. React shows the evidence and durable
timeline, FastAPI coordinates the agent, and PostgreSQL enforces transactions and session isolation.

### 90-second technical explanation

The browser creates an isolated eight-case demo session and starts an investigation through FastAPI.
A typed LangGraph agent sends Gemini the schemas discovered from a private official-SDK MCP
subprocess. Gemini selects tools; MCP reads only the authorized session/case through a restricted
PostgreSQL role and RLS. Deterministic services compute quantity, price and duplicate exposure.
Gemini then returns schema-constrained findings, but Pydantic plus evidence, material-coverage,
typed-financial and action validators decide whether they are acceptable. One repair is allowed.
Progress is stored and streamed through replayable SSE. A supported proposal is inert until a human
decision and a separate execution request pass digest, expiry, evidence-version, idempotency and
transaction checks. The project has deterministic offline evaluation and retained live evidence,
but it is a synthetic demonstration with two incomplete production QA boundaries.

### Five-minute architecture walkthrough

1. Start with the problem: evidence is spread across procurement records, and a chatbot alone cannot
   establish authoritative amounts or safely write state.
2. Explain the React workspace and signed anonymous demo session. Every session owns cloned
   synthetic cases and cannot access another session's identifiers.
3. Show FastAPI creating a durable run and the single-worker task manager starting LangGraph.
4. Explain genuine model tool selection: Gemini receives discovered schemas, while every selected
   call crosses the official MCP stdio protocol.
5. Describe the restricted MCP process: minimal environment, read-only runtime role, transaction-
   local RLS scope, no mutation tools or provider key.
6. Walk through deterministic reconciliation and the structured-output validators. Emphasize that
   the model explains trusted claims; it does not define them.
7. Show persisted numbered events and SSE replay. Clarify lifecycle streaming versus token streaming.
8. Explain proposal binding, human decision, separate execution, row locks, idempotency and atomic
   audit.
9. Close with evidence: 253/253 final regression, 8/8 valid plus 8/8 safely rejected mock-provider
   cases, eight accepted live scenarios, and 30/30 owner acceptance in Phases 3, 6 and 8. Keep these
   populations separate rather than presenting a combined accuracy rate.
10. State limitations: free hosting, one worker, Gemini variability, synthetic data and the
    unrevoked Browser B session whose natural expiry was not independently verified.

## RO-07 example walkthrough

RO-07 contains a purchase order for 50 cordless drills at INR 7,000 each, a receipt for 42 drills and
an invoice for 50 drills at INR 7,600 each.

1. Gemini chooses evidence tools through MCP. The server can retrieve the invoice, purchase order,
   receipt and reconciliation evidence; the model has no direct database access.
2. The deterministic reconciliation identifies eight invoiced-but-unreceived drills. Using the
   supported invoiced price basis, quantity exposure is 8 × INR 7,600 = **INR 60,800**.
3. For the 42 received drills, the price difference is INR 7,600 − INR 7,000 = INR 600. Price
   exposure is 42 × INR 600 = **INR 25,200**.
4. The combined exposure is **INR 86,000**. The typed validator prevents assigning that total to
   either component or counting a component twice.
5. Gemini generates quantity and price findings with evidence references. The output schema,
   material coverage, exact amounts, currency, references and action eligibility are checked.
6. A valid `HOLD_INVOICE` proposal requires human approval. Approval itself does not hold the
   invoice; a separate execution request revalidates the digest, expiry and evidence version.
7. Execution changes only the session-owned synthetic invoice/case and writes a before/after audit
   event in the same transaction. Refresh and later deployments retain the history in PostgreSQL.

The RO-07 arithmetic is defined in `backend/app/services/reconciliation.py`, verified in
`tests/unit/test_reconciliation.py` and `tests/unit/test_typed_financial_validation.py`, and recorded
in the versioned evaluation dataset.
