# Phase 2, Part 1 report — backend engine foundation

**Date:** 10 December 2026  
**Workspace:** repository root  
**Branch:** `main`  
**Decision:** GO. Prompt 3 has not been started.

## Executive summary

The backend foundation is operational. A dedicated digest-pinned PostgreSQL 17.12 container runs on localhost port 5433 without changing the existing AgentScope stack. Alembic creates the schema and read-only MCP role policies. FastAPI exposes session initialization, dashboard, case, and source-record APIs backed by eight fictional procurement scenarios. The test suite, static checks, dependency audit, migration round trip, persistence restart, live HTTP checks, and a real Gemini native tool-call round trip all passed.

No commit, push, publication, paid provisioning, Phase 3 work, production MCP implementation, orchestration, approval execution, streaming, React UI, or public deployment was performed.

## Infrastructure and connectivity

- Compose project: `resolveops-ai`; container: `resolveops-ai-postgres-1`.
- Image: PostgreSQL 17.12 on Alpine 3.25, pinned by multi-architecture digest.
- Binding: `127.0.0.1:5433` to container port 5432; a dedicated named volume and network avoid collision with AgentScope.
- Health check passed. A real SQL `SELECT count(*) FROM demo_sessions` returned 1.
- Persistence passed: the same query returned 1 before and after restarting only the ResolveOps PostgreSQL container.
- The five AgentScope containers remained running with their original ports: API 8000, web 3000, PostgreSQL 5432, Redis 6379, and the worker's internal 8000.

## Dependencies and provider feasibility

`uv.lock` provides a reproducible Python 3.12 environment. Direct application pins include FastAPI 0.166.0, SQLAlchemy 2.1.10, Alembic 1.20.1, psycopg 3.3.10, Pydantic Settings 2.16.4, Uvicorn 0.56.0, google-genai 3.9.0, pytest 9.2.0, HTTPX 0.29.0, and Ruff 0.17.6.

The verified provider/model pair is Gemini `gemini-3.5-flash-lite` with `google-genai==3.9.0`. The real smoke test:

1. required exactly one native `lookup_approved_code` function call;
2. validated the argument as `{"key": "phase-two"}`;
3. returned deterministic code 42 to the model;
4. disabled further tool calls for the completion turn; and
5. validated the final JSON against a Pydantic schema.

Sanitized evidence is stored at `artifacts/provider-smoke/gemini-tool-call.json`. The successful calls measured 3,577 ms and 1,274 ms, with provider-reported totals of 89 and 138 tokens. Earlier 503 capacity errors, a retired-model 404, and schema/protocol corrections remain recorded in the development journal.

## Database entities and migrations

The initial Alembic migration implements demo sessions, suppliers, purchase orders and items, invoices and items, goods receipts and items, payments, policy documents, investigation cases, agent runs, tool executions, run events, findings, action proposals, approvals, and audit events. It adds relational checks, session-aware foreign keys, exact numeric types, indexes, grants, and row-level policies for the future read-only MCP role.

The isolated `resolveops_test` database completed upgrade, downgrade-to-base, and upgrade-to-head verification. Automated tests refuse to truncate any URL not ending in `/resolveops_test`.

## Synthetic dataset

Every new demo session receives eight isolated fictional cases:

| Label | Scenario |
| --- | --- |
| RO-01 | Quantity mismatch: 100 ordered/invoiced, 90 received, INR 5,000,000 invoice |
| RO-02 | Duplicate invoice/payment history |
| RO-03 | Price variance |
| RO-04 | Missing goods receipt |
| RO-05 | Masked supplier bank-detail mismatch |
| RO-06 | Fully matched no-discrepancy control |
| RO-07 | Combined quantity and price variance without double-counting |
| RO-08 | Untrusted note containing prompt-injection text |

Six fictional policy records seed idempotently. Session creation clones the case dataset with fresh IDs; exact `Decimal`/PostgreSQL `NUMERIC` values avoid binary floating-point errors.

## Implemented APIs

- `GET /health` and `GET /ready`
- `POST /api/v1/sessions`
- `GET /api/v1/dashboard`
- `GET /api/v1/cases` with bounded pagination and search
- `GET /api/v1/cases/{case_id}`
- `GET /api/v1/cases/{case_id}/invoice`
- `GET /api/v1/cases/{case_id}/purchase-order`
- `GET /api/v1/cases/{case_id}/goods-receipts`
- `GET /api/v1/cases/{case_id}/payments`
- `GET /api/v1/cases/{case_id}/supplier`
- `GET /openapi.json` and `GET /docs`

All errors use a structured envelope. Tests cover malformed/missing identifiers, authentication failure, pagination limits, missing source records, foreign-session case IDs, and tampered cookies.

## Session isolation and security

FastAPI validates HTTP inputs against typed schemas. `POST /api/v1/sessions` issues a signed, HttpOnly, SameSite cookie while storing only a token hash. Every protected repository query includes the server-resolved demo-session ID; a case UUID from another session returns 404. Composite foreign keys and PostgreSQL row-level policies provide additional data-boundary checks. The future MCP credential has only scoped `SELECT`; tests prove both row filtering and a denied `UPDATE`.

Supplier data is masked, CORS is restricted, security headers are set, unexpected errors are generic, and real credentials stay in ignored `.env`. An exact-value scan found zero copies of the Gemini key outside `.env`. `.env`, virtual environments, caches, keys, and reference PDFs are Git-ignored. Public rate limiting remains a pre-deployment hardening task; the current API is local, read-only, and session-scoped.

In simple terms: Alembic makes PostgreSQL's tables repeatable; SQLAlchemy maps those tables to Python; FastAPI validates browser requests; the signed cookie identifies the demo session; and repository filters plus database policies prevent one session from reading another session's records.

## Verification evidence

| Check | Command or observation | Result |
| --- | --- | --- |
| Automated suite | `uv run pytest -q` | 26 passed in 16.61s; 0 failed, 0 skipped |
| Lint and format | Ruff check and format check | Passed; 43 files formatted |
| Dependency audit | `pip-audit --path .venv\Lib\site-packages` | No known vulnerabilities found |
| Migrations | Alembic upgrade/downgrade/upgrade on `resolveops_test` | Passed |
| Live API | health, readiness, session, eight cases, RO-01 records, OpenAPI | Passed |
| Persistence | session count before/after PostgreSQL restart | 1 / 1 |
| Gemini | native call, tool result, structured completion | Passed on `gemini-3.5-flash-lite` |
| Secret scan | exact configured key outside `.env` | 0 matches |

Verified local URLs:

- API: `http://127.0.0.1:8001`
- OpenAPI UI: `http://127.0.0.1:8001/docs`
- OpenAPI JSON: `http://127.0.0.1:8001/openapi.json`
- PostgreSQL: `127.0.0.1:5433`

## Acceptance audit

| ID | Status | Evidence |
| --- | --- | --- |
| A01 | PASS | Correct workspace, AGENTS.md, Phase 1 report, requirements, roadmap, journal, and supporting plans inspected. |
| A02 | PASS | Dedicated digest-pinned PostgreSQL container is healthy on port 5433. |
| A03 | PASS | Actual session-count SQL query executed before and after restart. |
| A04 | PASS | Exact direct pins plus `uv.lock`; clean project-local environment installed. |
| A05 | PASS | Modular configuration, DB, model, repository, service, schema, API, and error modules implemented. |
| A06 | PASS | Initial migration applied; test database downgrade/upgrade round trip passed. |
| A07 | PASS | All required procurement, case, run, tool, proposal, approval, and audit entities implemented. |
| A08 | PASS | RO-01 through RO-08 returned from the live API. |
| A09 | PASS | Policy seeding and repeat initialization behavior covered by integration tests. |
| A10 | PASS | Exact numeric schema and Decimal reconciliation tests passed; RO-01 values verified. |
| A11 | PASS | Separate-session and foreign-ID tests passed; repository filters and RLS are present. |
| A12 | PASS | Versioned session/dashboard/case/source-record REST APIs tested. |
| A13 | PASS | Live `/health` and database-backed `/ready` returned success. |
| A14 | PASS | Structured validation/authentication/not-found errors and bounds tested. |
| A15 | PASS | Ignore rules verified; exact secret scan found zero copies outside `.env`. |
| A16 | PASS | Real Gemini native function call and structured result round trip completed with sanitized evidence. |
| A17 | PASS | 26 tests passed; Ruff and dependency audit passed. |
| A18 | PASS | Scoped MCP role can read only its session and cannot update. |
| A19 | PASS | AgentScope container inventory and ports remained unchanged after ResolveOps restart. |
| A20 | PASS | README, dataset/API/local guides, requirements, risks, journal, and this report updated. |

## Requirement coverage and decisions

R01 is VERIFIED with the eight-case dataset, live API, and 26-test evidence. R02–R18 remain PLANNED because their final orchestration, MCP, observability, approval, streaming, React, and UX evidence belongs to later prompts. The Phase 2 provider check reduces feasibility risk but does not falsely mark those later requirements complete.

The main decisions were to use one modular service, exact database arithmetic, a per-session cloned demo dataset, signed cookies, repository scoping plus database RLS, a separate read-only future-MCP role, and a real provider smoke check outside ordinary tests. Redis, embeddings, a second web service, public rate limiting, and production orchestration would add complexity before their phase and were deliberately deferred.

## Startup for a new developer

1. Copy `.env.example` to ignored `.env` and provide local random database/session values plus the server-only Gemini key.
2. Run `uv sync --all-groups`.
3. Run `docker compose up -d --wait`.
4. Run `.\.venv\Scripts\alembic.exe upgrade head`.
5. Run `.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8001`.
6. Open `http://127.0.0.1:8001/docs` and call `POST /api/v1/sessions` before protected endpoints.

## Remaining risks and next step

There is no critical blocker and no manual action is required for this gate. Provider capacity can fluctuate, public abuse controls are not yet implemented, and production authentication/identity is intentionally outside this demo phase. Prompt 3 should implement the real MCP boundary and bounded agent orchestration against these session-scoped records, but only after explicit user authorization.

**GO — YOU CAN MOVE AHEAD WITH PROMPT 3.**
