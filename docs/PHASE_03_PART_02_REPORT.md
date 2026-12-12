# Phase 3 Part 2 completion report

**Prompt:** 5 of 12  
**Date:** 11 December 2026  
**Project:** ResolveOps AI: An Agentic AI Platform for Intelligent Procurement Exception
Management and Resolution

## Executive summary

Prompt 5 is implemented locally. A browser can select any seeded case, start the genuine Gemini /
LangGraph / MCP investigation, observe durable live progress, stop server work, review validated
findings, decide an exact proposal, execute an approved synthetic change, and reload persistent
history. The backend remains the authority for sessions, proposal integrity, approval, execution,
and audit state.

The automated gate passes. Independent candidate testing does not: all 30 manual cases are
deliberately `NOT TESTED`. No commit, push, public deployment, paid infrastructure, AgentScope
change, or Prompt 6 work occurred.

## Implemented workflow

- FastAPI endpoints create attempts, return history/detail/findings/proposals/audit data, replay and
  tail SSE events, stop tasks, decide proposals, and execute approved actions.
- PostgreSQL stores lifecycle state, monotonically numbered sanitized events, findings, exact
  proposals, human decisions, before/after action audits, metrics, and terminal recovery state.
- A single-process task manager owns async work. The supported local deployment is exactly one API
  worker. Startup marks abandoned active work `INTERRUPTED`.
- React 19 + TypeScript 6 + Vite displays all eight cases, actual business records, live events,
  findings, approvals, actions, audit/history, metrics, loading/errors/retry and terminal states.

## Streaming and cancellation

SSE is real and incremental at run, model, tool, MCP, validation, and terminal boundaries. Events
are stored before delivery, replay from `Last-Event-ID`/`after`, use stable sequence numbers, and
send bounded heartbeats. React de-duplicates and sorts them. Gemini's adapter returns complete
turns, so token-level provider chunks are unavailable; no fake typing animation exists.

Stop persists `CANCEL_REQUESTED`, cancels the owned task, prevents more scheduling, closes provider
and MCP resources, invalidates pending proposals, and emits `run.cancelled` only after backend
termination. Browser disconnect alone does not stop work. A live defect in cleanup/error precedence
and a missing React cancellation subscription were both retained in the journal, corrected, and
retested.

## Approval and transaction security

The model only proposes. The server binds approval to canonical proposal JSON, a SHA-256 digest,
session/case/run scope, allowlisted action, evidence and policy references, evidence version, and
expiry. Row locks, idempotency keys, HttpOnly session identity, origin checks, and the explicit CSRF
header protect decisions. Stale, modified, expired, cancelled, foreign, rejected, or already
resolved proposals fail closed.

Execution separately revalidates the proposal and business state. `HOLD_INVOICE`,
`FLAG_DUPLICATE`, and `CREATE_REVIEW_TASK` are the only deterministic action categories. The
business change and before/after audit event commit in one transaction. Repetition returns the
prior result and creates no second mutation. Concurrency and rollback have database-backed tests.

## Actual browser/API evidence

| Case/run | Result | Actual measured evidence |
| --- | --- | --- |
| RO-01 `e4d704a0-95c1-426c-a3d8-f338ef9b5b01` | Approved and executed `HOLD_INVOICE` | 4 model calls, 9 MCP tools, 18,226 reported tokens, 9,300 ms model latency; invoice `PENDING_REVIEW → ON_HOLD`, case `OPEN → ACTION_EXECUTED` |
| RO-04 `5833d653-10f0-45f5-8170-1b165d920120` | Completed with insufficient evidence | 4 model calls, 9 MCP tools, 14,533 tokens, 15,992 ms model latency; missing receipt, exposure unknown, no proposal |
| RO-05 `049b5fda-0e85-4e3f-884f-8c7ea8096bab` | Confirmed cancellation | Ordered events queued → initialized → model started → cancellation requested → cancelled; zero completed model/tools, no proposal, no business mutation |

The final browser screenshot showed the RO-05 `CANCELLED` badge and all five timeline events; the
browser console contained no warnings or errors. Sanitized machine-readable evidence is in
[`artifacts/live-workflow/phase-03-part-02.json`](../artifacts/live-workflow/phase-03-part-02.json).

## Resource observation

Prompt 4's four runs reported 64,151 tokens. The new RO-01 used 18,226 versus 18,376 previously
(-150, 0.8%); RO-04 used 14,533 versus 14,010 (+523, 3.7%). This does not establish a general
improvement. Inspection found that provider conversation contents are retained once and the
application-side message list stores metadata rather than duplicate raw contents. Tool results and
repair evidence remain necessary for grounded output. No context was removed without evidence.

## Automated verification

| Check | Result |
| --- | --- |
| Baseline before implementation | PASS — 82 backend tests |
| Final backend regression | PASS — 95 tests in 56.73 s, no failures/skips |
| Focused lifecycle API suite | PASS — 5 tests |
| Frontend tests | PASS — 3 files, 4 tests |
| TypeScript / ESLint / Prettier / Vite | PASS / PASS / PASS / PASS |
| Python compilation / Ruff lint / Ruff format | PASS / PASS / PASS |
| npm audit | PASS — 0 vulnerabilities |
| pip-audit | PASS — no known vulnerabilities; local non-PyPI `orjson` shim explicitly skipped |
| Lock checks | PASS — npm lock present; uv resolved 80 packages with lock unchanged |
| Gemini secret scan | PASS — 0 occurrences outside ignored `.env`; value never printed |
| Docker and services | PASS — project PostgreSQL healthy; AgentScope containers left untouched |

## Acceptance criteria D01–D30

| ID | Status | Supporting evidence |
| --- | --- | --- |
| D01 | PASS | Required code, documents, locks, migrations, shim and Prompt 4 artifact inspected |
| D02 | PASS | 82-test baseline passed before changes |
| D03 | PASS | Versioned lifecycle routes and live browser start/detail/history calls |
| D04 | PASS | Durable queued/running/awaiting/approved/rejected/completed/cancelled/failed/interrupted states |
| D05 | PASS | Real progress visibly arrived before completion in RO-01/RO-04 |
| D06 | PASS | Database sequence, replay query and integration test |
| D07 | PASS | Stored run/event reload, EventSource recovery and reducer de-duplication |
| D08 | PASS | Live RO-05 ended `CANCELLED`; active-task regression passes |
| D09 | PASS | Cancellation invalidates proposal and execution revalidates run |
| D10 | PASS | Scoped async MCP context and provider cleanup; cancellation tests pass |
| D11 | PASS | Exact evidence/policy/version/digest-bound proposals persisted |
| D12 | PASS | Separate guarded server decision required before execution |
| D13 | PASS | Rejection tests show no business mutation |
| D14 | PASS | Stale, wrong digest and modified payload tests fail closed |
| D15 | PASS | Composite session scope and foreign-client 404 tests |
| D16 | PASS | Unapproved execution returns conflict with no write |
| D17 | PASS | Live RO-01 atomic before/after mutation and audit |
| D18 | PASS | Repeated execution returns recorded result; one audit event |
| D19 | PASS | Two simultaneous decision sessions produce one approval and one conflict |
| D20 | PASS | Browser reload/API/database show human and system audit entries |
| D21 | PASS | React/TypeScript console compiled, built and operated in browser |
| D22 | PASS | Queue displayed RO-01 through RO-08 from API |
| D23 | PASS | Browser displayed genuine model/tool/MCP named events |
| D24 | PASS | Live approve/execute and stop controls changed server state |
| D25 | PASS | Idle/loading/live/reconnecting/error/retry and terminal components/tests |
| D26 | PASS | Real Gemini RO-01 and RO-04 through browser/API; real RO-05 cancellation |
| D27 | PASS | Displayed metrics matched stored run values |
| D28 | PASS | Session/CSRF/redaction tests, audit and zero-value secret scan |
| D29 | PASS | 95 backend + 4 frontend tests and all build/check gates pass |
| D30 | PASS | Required docs and exactly 30 `NOT TESTED` manual cases created |

## R01–R18 reassessment

R01–R12 remain `VERIFIED` from Prompt 4 evidence. R13–R18 are now `VERIFIED` by the passing
React build/browser operation, real SSE, confirmed cancellation, factual timeline, backend human
gate/transaction, and visible lifecycle/error/retry states. Public deployment and the candidate's
manual QA are separate release gates and do not change this local implementation evidence.

## Known limitations and next gate

- The candidate must execute all 30 cases in
  [`docs/qa/PHASE_03_MANUAL_QA.md`](qa/PHASE_03_MANUAL_QA.md); all remain `NOT TESTED`.
- Exactly one API worker is supported until task ownership moves to a durable worker queue.
- Streaming is event-level, not Gemini token-level, because the provider adapter returns full turns.
- Provider work accepted before cancellation may still be billed.
- The local stdlib JSON compatibility package is tested but is not a PyPI package and is skipped by
  `pip-audit`; Linux container verification remains part of deployment work.
- The UI is a QA console, not the Phase 4 visual product dashboard.

## Access

The verified URLs are:

- QA console: `http://localhost:5173`
- Backend health: `http://127.0.0.1:8001/health`
- API documentation: `http://127.0.0.1:8001/docs`

Exact restart commands are in [`docs/24_LOCAL_QA_INTERFACE_GUIDE.md`](24_LOCAL_QA_INTERFACE_GUIDE.md).
The PostgreSQL, backend and frontend services were left running. Do not start Prompt 6 until the
candidate completes the manual gate and corrections, if any.
