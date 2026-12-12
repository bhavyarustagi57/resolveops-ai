# Local development guide

## One-time setup

1. Copy `.env.example` to `.env` only if no `.env` exists. Fill local placeholders without committing the file. Preserve `GEMINI_API_KEY`.
2. Install the locked dependencies:

   ```powershell
   uv sync --all-groups
   ```

3. Start the dedicated database project:

   ```powershell
   docker compose up -d --wait
   ```

   This creates only the `resolveops-ai` network, volume, and PostgreSQL container. It binds `127.0.0.1:5433` to container port 5432. The image is pinned to PostgreSQL 17.12 on Alpine 3.25 and to the verified multi-architecture digest in `compose.yaml`.

4. Apply migrations:

   ```powershell
   .\.venv\Scripts\alembic.exe upgrade head
   ```

5. Start FastAPI:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8001
   ```

Verified URLs:

- API: `http://127.0.0.1:8001`
- OpenAPI UI: `http://127.0.0.1:8001/docs`
- OpenAPI JSON: `http://127.0.0.1:8001/openapi.json`

Create session data with `POST /api/v1/sessions`. Reference policy seeding is idempotent; the endpoint intentionally creates a new isolated evaluator session each time.

## Tests and checks

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check backend tests scripts
.\.venv\Scripts\ruff.exe format --check backend tests scripts
```

Ordinary tests never call Gemini. The live, cost-conscious provider check is separate:

```powershell
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe scripts\live_gemini_smoke.py
Remove-Item Env:PYTHONPATH
```

The verified local model is `gemini-3.5-flash-lite` with `google-genai==3.9.0`. The live script prints and stores only model ID, SDK version, validated tool-call facts, latency, and usage counts. It never prints the API key.

## Database roles

The application credential owns migrations and transactions. The local `resolveops_mcp` role receives only `SELECT` on policy and procurement evidence tables. Production uses the independently SQL-created `resolveops_mcp_runtime` role. PostgreSQL row-level security requires the server to set `app.demo_session_id`; without that scope it sees no session-owned rows. The MCP transaction is explicitly read-only and has no write grants. Tests exercise both the row filter and a denied `UPDATE`.

## Safe reset

Never reset a database by guessing its name or by reusing another project's container. Confirm `docker compose ls` shows project `resolveops-ai` first.

To remove only the ResolveOps development container while preserving data:

```powershell
docker compose down
```

Removing the persistent volume is destructive and is **not** part of normal startup or tests. Run it only after manually confirming the project name and accepting loss of synthetic local data:

```powershell
docker compose down --volumes
```

Automated tests validate that `TEST_DATABASE_URL` ends in `/resolveops_test` before truncating test rows. They never reset the development database or AgentScope services.

## How the pieces fit together

FastAPI validates HTTP input and returns the OpenAPI contract. A signed HttpOnly cookie proves which demo session is making the request. Repository queries always add that session ID, so an opaque case ID alone grants nothing. SQLAlchemy maps typed Python models to PostgreSQL, while Alembic applies the same versioned schema on a fresh machine. PostgreSQL supplies exact numeric arithmetic, relational constraints, transactions, and a second read-only/RLS boundary for future MCP tools.

Current patterns were checked against the official [FastAPI dependency and cookie documentation](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/), [FastAPI response reference](https://fastapi.tiangolo.com/reference/response/), [SQLAlchemy session transaction documentation](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html), [Alembic tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html), and [Gemini function-calling guide](https://ai.google.dev/gemini-api/docs/function-calling).
