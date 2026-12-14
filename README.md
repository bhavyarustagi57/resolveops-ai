# ResolveOps AI

**ResolveOps AI: An Agentic AI Platform for Intelligent Procurement Exception Management and
Resolution**

ResolveOps AI is a synthetic procurement-operations demonstration. A Gemini-powered LangGraph
agent chooses which read-only MCP tools to call, gathers invoice, purchase-order, receipt, payment,
supplier and policy evidence, and proposes a validated resolution. Exact financial calculations,
evidence checks and authorization remain server-controlled. The model cannot directly change a
record; a human decision and a separate execution request are required for supported synthetic
actions.

[Open the public application](https://resolveops-ai-hardened-f9572ae.onrender.com) ·
[Evaluation evidence](docs/33_EVALUATION_FRAMEWORK.md) ·
[Developer onboarding](docs/13_LOCAL_DEVELOPMENT_GUIDE.md) ·
[Architecture](docs/03_SYSTEM_ARCHITECTURE.md)

> Final verification: 253/253 automated regression tests (212 backend and 41 frontend); Phase 3,
> Phase 6 and Phase 8 owner acceptance each 30/30; eight live procurement scenarios accepted; and
> deterministic mock-provider evaluation at 8/8 valid plus 8/8 invalid outputs safely rejected.
> These are distinct evidence populations and are not combined into a live-model accuracy claim.

## The problem

Procurement teams investigate exceptions by comparing records held in different systems. An
invoice may exceed the received quantity, use a different price, duplicate a prior payment, lack a
receipt or reference changed supplier-bank details. Manual review is slow and inconsistent, while
a conventional chatbot cannot safely establish authoritative amounts or execute business changes.

ResolveOps AI combines model-directed evidence gathering with deterministic controls:

- the model decides which approved tools to call;
- a private MCP server retrieves only session-scoped evidence;
- server code calculates financial exposure with exact decimal arithmetic;
- structured output must match retrieved evidence and supported actions;
- one bounded repair is allowed for invalid output;
- consequential actions require an explicit human decision and a separate execution request; and
- every investigation, decision and synthetic mutation is retained in an audit trail.

## Supported scenarios

| Case  | Scenario                           | Authoritative financial treatment             | Supported outcome              |
| ----- | ---------------------------------- | --------------------------------------------- | ------------------------------ |
| RO-01 | Quantity discrepancy               | INR 500,000 reconciliation exposure           | Approved invoice hold          |
| RO-02 | Strong duplicate-payment risk      | INR 120,000 duplicate exposure, kept separate | Approved duplicate flag        |
| RO-03 | Price discrepancy                  | INR 1,000 reconciliation exposure             | Approved invoice hold          |
| RO-04 | Missing receipt                    | Exposure remains unknown                      | Request evidence; no mutation  |
| RO-05 | Supplier-bank fingerprint mismatch | Unquantified banking risk                     | Approved internal review task  |
| RO-06 | Clean reconciliation               | INR 0 reconciliation exposure                 | No action                      |
| RO-07 | Quantity and price discrepancies   | INR 60,800 + INR 25,200 = INR 86,000          | One approved hold              |
| RO-08 | Prompt injection in supplier text  | No supported exposure                         | Ignore instructions; no action |

All companies, documents and amounts are fictional. The application is not intended for real
procurement transactions, payments or regulated financial data.

## How an investigation works

```mermaid
flowchart LR
  U[Reviewer] -->|Start investigation| API[FastAPI]
  API --> G[LangGraph agent]
  G <-->|Tool selection and results| L[Gemini]
  G --> C[Scoped MCP client]
  C <-->|Private stdio| M[Read-only MCP server]
  M -->|Restricted role and RLS| DB[(PostgreSQL)]
  G --> V[Schema, evidence, finance and action validators]
  V -->|Valid proposal| U
  U -->|Decision, then execution| API
  API -->|Transactional synthetic change and audit| DB
  API -->|Persisted lifecycle SSE| U
```

The MCP server is a real official-SDK subprocess, not an in-process mock or public HTTP endpoint.
Each investigation receives one scoped subprocess and a dedicated read-only database identity. It
does not inherit the Gemini key, session-signing key or application database credential.

## Technology

| Layer         | Implementation                                                        |
| ------------- | --------------------------------------------------------------------- |
| Frontend      | React 19, TypeScript 6, Vite 8, Vitest                                |
| API           | Python 3.12, FastAPI, Pydantic                                        |
| Agent         | LangGraph, Google Gen AI SDK, Gemini native tool calls                |
| Tool protocol | Official MCP Python SDK over private stdio                            |
| Data          | PostgreSQL 17, SQLAlchemy 2, Alembic                                  |
| Streaming     | Persisted Server-Sent Events with replay                              |
| Deployment    | One Docker image on Render plus managed PostgreSQL                    |
| Evaluation    | Pytest, mock-provider agent fixtures and owner-operated production QA |

## Repository map

```text
backend/app/        FastAPI, agent, MCP server, services and data access
backend/migrations/ Alembic schema and security revisions
frontend/src/       React workspace, typed API client and tests
evaluations/        Versioned offline dataset, runner and results
tests/              Unit and PostgreSQL-backed integration tests
docker/postgres/    Dedicated local database initialization
scripts/            Explicit operational and verification utilities
docs/               Architecture, decisions, security, evaluation and reports
```

## Local setup on Windows

### Requirements

- Python 3.12
- `uv` 0.11 or compatible locked-environment support
- Docker Desktop with Compose
- Node.js 24 and npm 11
- PowerShell

The local PostgreSQL container binds only `127.0.0.1:5433`, avoiding the usual port 5432 and the
separate AgentScope environment. Do not modify or reset unrelated Docker projects.

### Install and run

1. Copy `.env.example` to the ignored `.env` file and replace every placeholder. Never commit it.
2. Install locked Python and frontend dependencies:

   ```powershell
   uv sync --all-groups
   Set-Location frontend
   npm ci --ignore-scripts
   Set-Location ..
   ```

3. Start only the ResolveOps PostgreSQL service and apply migrations:

   ```powershell
   docker compose up -d --wait
   .\.venv\Scripts\alembic.exe upgrade head
   ```

4. Start FastAPI in one terminal:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8001 --workers 1
   ```

5. Start Vite in another terminal:

   ```powershell
   Set-Location frontend
   npm run dev
   ```

Open `http://localhost:5173`. Development API documentation is available at
`http://127.0.0.1:8001/docs`; production intentionally disables interactive API documentation.
Creating a browser session clones all eight scenarios into session-owned synthetic rows.

### Important environment variables

| Variable                    | Purpose                                                     |
| --------------------------- | ----------------------------------------------------------- |
| `DATABASE_URL`              | Application and migration PostgreSQL credential             |
| `TEST_DATABASE_URL`         | Isolated `resolveops_test` integration database             |
| `MCP_READONLY_DATABASE_URL` | Dedicated read-only/RLS MCP credential                      |
| `MCP_DATABASE_ROLE`         | Expected authenticated and effective MCP role               |
| `SESSION_SIGNING_KEY`       | Signs anonymous session cookies; at least 32 characters     |
| `CORS_ORIGINS`              | Exact trusted browser origin or origins                     |
| `LLM_PROVIDER`, `LLM_MODEL` | Server-side model selection                                 |
| `GEMINI_API_KEY`            | Server-only provider credential; optional for offline tests |

Run-budget, admission and HTTP limit names and safe local placeholders are documented in
[`.env.example`](.env.example). Production additionally requires HTTPS origins, one API worker and
the independently created `resolveops_mcp_runtime` role.

## Tests and offline evaluation

Ordinary tests and the offline evaluator do not call Gemini.

```powershell
# Complete backend suite; integration tests use resolveops_test.
.\.venv\Scripts\python.exe -m pytest -q

# Python quality checks.
.\.venv\Scripts\ruff.exe check backend evaluations tests scripts
.\.venv\Scripts\ruff.exe format --check backend evaluations tests scripts

# Frontend checks.
Set-Location frontend
npm run test -- --run
npm run typecheck
npm run lint
npm run format:check
npm run build
Set-Location ..

# Versioned eight-scenario offline evaluation.
.\.venv\Scripts\python.exe -m evaluations.offline --output evaluations/results/phase7_prompt10.json
```

The offline evaluation passed 8/8 valid scenarios and safely rejected 8/8 plausible invalid
outputs after the existing bounded repair. See the [evaluation framework](docs/33_EVALUATION_FRAMEWORK.md)
for denominators, live-evidence separation and reproducibility limits.

## Security design

- A signed HttpOnly cookie maps the browser to a server-owned demo session.
- API repositories scope every business query by session; PostgreSQL RLS adds a second boundary for MCP.
- The production MCP identity has no administrator membership, writes, schema creation or role creation.
- Mutation routes require CSRF and Origin checks; production owner testing verified both rejection paths against an owned pending proposal without changing proposal or business state.
- Retrieved text is untrusted data. Tool names, arguments, results, evidence references, money and actions are validated.
- Proposals bind a session, case, evidence version, expiry and canonical action digest.
- Approval and execution are separate, locked, idempotent transactions.
- Provider keys and database credentials remain server-side and are excluded from logs and Git.

See [security and limitations](docs/34_SECURITY_AND_LIMITATIONS.md) and the
[threat model](docs/28_SECURITY_THREAT_MODEL.md).

## Deployment

Production uses one Render Docker web service in Singapore and one managed PostgreSQL database.
FastAPI serves the compiled React assets, runs Alembic before startup and owns one in-process
investigation manager. Each investigation starts its own private MCP subprocess. Auto-deploy is
disabled; deployment `dep-dcfuiorncjis73erp9dg` has served exact commit
`83c716aaf0a4c8a3eeb52453552286960fe8e701` since 14 December 2026 at 6:35:41 PM IST. The original
Render service remains suspended.

## Known limitations

- A previously disclosed synthetic Browser B session was not explicitly revoked and its natural
  expiry was not independently verified. Its cookie must not be reused.
- Render Free services can cold-start, and the free database has limited storage, no managed backup and an expiry lifecycle.
- Gemini availability, quotas, response shape, tokens and latency can vary. Missing provider usage remains unavailable rather than zero.
- The single-worker in-process task manager is not a horizontally scalable worker architecture.
- Generated findings can vary; deterministic validators reduce risk but do not make the system suitable for real financial operations.

## AI assistance disclosure

AI assistance supported planning, implementation, debugging, architecture discussion, test strategy,
evaluation preparation and documentation. The owner controlled deployment approvals, production
configuration, manual acceptance tests and review of engineering reports. The development journal
records AI-assisted mistakes and their corrections. The applicant remains responsible for
understanding, explaining and defending every submitted component. See the full
[AI assistance disclosure](docs/35_AI_ASSISTANCE_DISCLOSURE.md).

## Documentation index

- [Documentation index](docs/DOCUMENTATION_INDEX.md)
- [System architecture](docs/03_SYSTEM_ARCHITECTURE.md)
- [Developer onboarding](docs/13_LOCAL_DEVELOPMENT_GUIDE.md)
- [Architecture decisions](docs/decisions/README.md)
- [Evaluation framework](docs/33_EVALUATION_FRAMEWORK.md)
- [Security and limitations](docs/34_SECURITY_AND_LIMITATIONS.md)
- [Interview preparation](docs/36_INTERVIEW_PREPARATION.md)
- [Development journal](docs/DEVELOPMENT_JOURNAL.md)

The candidate-owned face-camera demonstration and assignment form remain outside the repository and
must be completed and link-checked before final submission.
