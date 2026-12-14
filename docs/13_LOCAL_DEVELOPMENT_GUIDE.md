# Developer onboarding and local development

This guide takes a new developer from a clean checkout to the React application, FastAPI API,
dedicated PostgreSQL database, tests and offline evaluation. ResolveOps uses fictional records only.

## Prerequisites

| Software       | Supported/verified version                               | Purpose                             |
| -------------- | -------------------------------------------------------- | ----------------------------------- |
| Python         | 3.12 (`>=3.12,<3.13`)                                    | Backend and evaluation              |
| uv             | Lock-compatible; verified with 0.11.3                    | Python environment and dependencies |
| Docker Desktop | Compose support; verified with Docker 29                 | Dedicated PostgreSQL 17 service     |
| Node.js        | 24                                                       | Frontend toolchain                  |
| npm            | 11                                                       | Exact frontend lock installation    |
| PowerShell     | Windows PowerShell or PowerShell 7 for ordinary commands | Local command examples              |

The Compose project is named `resolveops-ai` and binds PostgreSQL to `127.0.0.1:5433`. Keep it
separate from AgentScope containers, volumes and data.

## Repository structure

| Path                   | Purpose                                                                |
| ---------------------- | ---------------------------------------------------------------------- |
| `backend/app/api`      | Health, sessions, case, investigation, decision and execution routes   |
| `backend/app/agent`    | LangGraph runtime, Gemini adapter, MCP client, events and task manager |
| `backend/app/services` | Exact reconciliation and transactional actions                         |
| `backend/app/tools`    | Eleven read-only business tools and schemas                            |
| `backend/migrations`   | Alembic schema, grants and RLS migrations                              |
| `frontend/src`         | React workspace, typed API client, lifecycle state and tests           |
| `evaluations`          | Versioned eight-scenario offline evaluation                            |
| `tests/unit`           | Fast deterministic checks without PostgreSQL unless stated             |
| `tests/integration`    | API, protocol and database-backed checks                               |
| `docker/postgres/init` | First-volume test database and restricted-role bootstrap               |
| `scripts`              | Explicit local/production verification utilities                       |
| `docs`                 | Architecture, decisions, evaluation, operations and reports            |

## First setup

### 1. Configure the environment

Copy `.env.example` to `.env` only when `.env` does not already exist. Replace every placeholder
with local values and keep the file ignored by Git.

```powershell
Copy-Item .env.example .env
```

Important local identities:

- `DATABASE_URL` uses the application owner for migrations and API transactions.
- `TEST_DATABASE_URL` must end in `/resolveops_test`.
- `MCP_READONLY_DATABASE_URL` uses the independently restricted
  `resolveops_mcp_runtime` role. The integration harness redirects this URL to
  `resolveops_test` without exposing its credential.
- `MCP_DATABASE_ROLE` is `resolveops_mcp_runtime` locally and in production.
- `SESSION_SIGNING_KEY` must contain at least 32 characters.
- `GEMINI_API_KEY` is not required for ordinary tests or offline evaluation.

Never paste credentials into documentation, terminal commands committed to history or issue logs.

### 2. Install locked dependencies

```powershell
uv sync --all-groups
Set-Location frontend
npm ci --ignore-scripts
Set-Location ..
```

`uv.lock` and `frontend/package-lock.json` are authoritative. Do not upgrade dependencies as part of
ordinary setup.

### 3. Start the dedicated database

```powershell
docker compose up -d --wait
docker compose ps
```

On the first creation of the volume, `docker/postgres/init/00-create-test-db-and-role.sh` creates
`resolveops_test` plus the local restricted roles. Existing volumes are preserved on restart.

### 4. Apply migrations

```powershell
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\alembic.exe current
```

The current head is `9c42a6d1e8f0`. Alembic creates tables, constraints, grants and RLS policies.
Before the first integration-test run on a new volume, apply the same migration head to
`resolveops_test` using the application-owner `TEST_DATABASE_URL`. Keep that URL in process memory;
do not paste or print it. The integration harness then uses only `resolveops_test` and the hardened
runtime role.
Do not run production migration helpers against local or production databases casually; they have
separate authorization gates.

### 5. Start the backend

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8001 --workers 1
```

Keep one worker because active investigation tasks are owned in process. Verify:

- `http://127.0.0.1:8001/health` — process health;
- `http://127.0.0.1:8001/ready` — PostgreSQL readiness;
- `http://127.0.0.1:8001/docs` — development-only OpenAPI interface; and
- `http://127.0.0.1:8001/openapi.json` — machine-readable API contract.

### 6. Start the frontend

In a second terminal:

```powershell
Set-Location frontend
npm run dev
```

Open `http://localhost:5173`. Vite proxies same-origin `/api` requests to FastAPI. The UI creates a
fresh demo session and receives eight session-owned cases.

## Synthetic data lifecycle

`POST /api/v1/sessions` creates a new anonymous demo session, seeds shared reference policies
idempotently and clones RO-01 through RO-08 in one transaction. Case titles do not expose expected
answers. The session cookie is signed and HttpOnly; only its hash-derived server identity scopes
data access.

Restarting services preserves existing rows because the Compose volume is durable. Creating a new
browser session creates another isolated dataset; it does not reset prior sessions.

## MCP lifecycle

Do not start the MCP server manually for normal investigations. `ScopedMCPClient` launches one
private stdio subprocess per run, performs protocol initialization and tool discovery, and closes it
on success, failure or cancellation. The child receives only its case/session scope and read-only
database settings. Run the genuine protocol checks with:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_mcp_protocol.py -q
```

## Gemini configuration

The configured provider is `gemini` and the verified model identifier is
`gemini-3.5-flash-lite`. Keep the key only in `.env`. Ordinary automated checks use controlled
providers. A real provider script exists but must be run only with explicit authorization because it
uses quota:

```powershell
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe scripts\live_gemini_smoke.py
Remove-Item Env:PYTHONPATH
```

Do not use that command for routine onboarding or regression work.

## Tests and evaluation

```powershell
# Backend unit and integration tests. Integration tests use resolveops_test.
.\.venv\Scripts\python.exe -m pytest -q

# Python lint and formatting checks.
.\.venv\Scripts\ruff.exe check backend evaluations tests scripts
.\.venv\Scripts\ruff.exe format --check backend evaluations tests scripts

# Frontend suite and build.
Set-Location frontend
npm run test -- --run
npm run typecheck
npm run lint
npm run format:check
npm run build
Set-Location ..

# Offline mock-provider evaluation; zero provider/network calls.
.\.venv\Scripts\python.exe -m evaluations.offline --output evaluations/results/phase7_prompt10.json
```

Tests verify that `TEST_DATABASE_URL` points to `resolveops_test` before database cleanup. They do
not reset the development database or touch AgentScope.

## Common problems

| Symptom                                   | Check                                          | Safe correction                                                           |
| ----------------------------------------- | ---------------------------------------------- | ------------------------------------------------------------------------- |
| Frontend connection refused               | `npm run dev` terminal and port 5173           | Start only Vite; do not change backend data                               |
| `/ready` fails                            | `docker compose ps` and PostgreSQL health      | Start the ResolveOps Compose project; preserve volume                     |
| Settings validation error                 | Missing/placeholder `.env` fields              | Compare names with `.env.example`; never print values                     |
| Alembic relation/revision error           | `alembic current` and `alembic heads`          | Stop and identify the database/revision before migrating                  |
| MCP initialization fails                  | Restricted URL, role and local migration       | Run focused MCP boundary tests; do not substitute app credentials         |
| API returns 401                           | Missing/expired demo-session cookie            | Create a fresh synthetic session                                          |
| Mutation returns 403                      | Missing CSRF header or rejected Origin         | Use the frontend or documented same-origin contract; do not bypass guards |
| Investigation returns 429                 | Active/global or per-session admission limit   | Wait for the window or active run; do not raise budgets casually          |
| Gemini output fails validation            | Persisted validation category and repair event | Preserve the attempt; validators must not be weakened                     |
| Free production service is slow initially | Render cold start                              | Wait for `/ready`; do not infer an application failure immediately        |

## Safe shutdown and restart

Stop Vite and Uvicorn with `Ctrl+C`. Then preserve the database volume:

```powershell
docker compose down
```

Restart with `docker compose up -d --wait`, then Uvicorn and Vite. Startup marks abandoned active
runs `INTERRUPTED`; it does not resume or execute a proposal.

`docker compose down --volumes` deletes local synthetic data and is not a normal troubleshooting
step. Use it only with explicit intent after confirming the Compose project. Never delete or restart
AgentScope containers or volumes for ResolveOps work.

## Where to read next

- [System architecture](03_SYSTEM_ARCHITECTURE.md)
- [Backend API](12_BACKEND_API_REFERENCE.md)
- [MCP integration](18_MCP_INTEGRATION_GUIDE.md)
- [Evaluation framework](33_EVALUATION_FRAMEWORK.md)
- [Security and limitations](34_SECURITY_AND_LIMITATIONS.md)
- [Architecture decisions](decisions/README.md)
