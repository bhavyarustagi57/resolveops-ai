# Phase 3 Reliability Patch Report

Date: 11 December 2026

## Outcome

The targeted provider reliability and token-optimization patch is implemented. It preserves the
LangGraph investigation flow, genuine Gemini native tool selection, genuine MCP execution,
deterministic financial calculations, session isolation, approval controls, and transactional
action execution. Prompt 6 remains blocked pending one owner-performed RO-03 retest.

No live Gemini request, browser automation, automated manual-QA case, database reset, commit,
push, deployment, Docker restart, PostgreSQL restart, or AgentScope change was performed.

## Confirmed causes and evidence limits

The failed RO-03 runs `0637dd26` and `9635f22c` completed MCP tool work and then failed at a later
Gemini request. Persisted events identified the SDK exception as `ServerError`, which establishes
an HTTP 5xx provider response but does not establish the exact status code. The old implementation
discarded the HTTP code and normalized status, so it would be incorrect to claim that either
historical failure was specifically HTTP 503. There is no retained evidence that these failures
were caused by HTTP 429, quota exhaustion, authentication, authorization, a client timeout, or an
application-side MCP failure.

The application had no bounded retry at the logical provider-request boundary. A transient 5xx
therefore terminated the investigation immediately. The second failed run also produced an
invalid final JSON candidate before its repair request encountered the provider failure. Earlier
RO-01 and RO-02 validation events show the same independent structured-output weakness.

High usage was caused by cumulative provider request totals: every evidence-gathering turn resent
the growing conversation and raw tool results, then finalization and repair repeated that context.
The final response was unconstrained during normal `AUTO` tool selection; only the repair path was
configured for JSON. Malformed output therefore added another large request.

The apparent RO-01 discrepancy is two different persisted runs, not an arithmetic defect:

- `e4d704a0-95c1-426c-a3d8-f338ef9b5b01`: 18,226 reported tokens.
- `935a265f-cc7b-4e6a-aefa-03b64c75a024`: 18,313 reported tokens.

## Files changed

- `backend/app/agent/provider.py`: bounded provider retries, safe provider error types, per-attempt
  metrics, explicit SDK retry suppression, compact constrained final requests, and truncation
  detection.
- `backend/app/agent/runtime.py`: logical request IDs, retry/failure events, deadline and
  cancellation propagation, evidence-coverage gate, non-authoritative draft handling, compact
  finalization context, one constrained repair, and complete/unknown usage accounting.
- `backend/app/agent/persistence.py`: persisted provider-attempt/retry counts and explicit unknown
  versus known token usage.
- `frontend/src/useWorkspace.ts`, `frontend/src/components/Timeline.tsx`, and
  `frontend/src/types.ts`: streamed retry events, sanitized user-facing failure/retry messages,
  and expanded usage metadata.
- `tests/unit/test_provider_reliability.py`, `tests/unit/test_finalization_reliability.py`,
  `tests/unit/test_agent_runtime_limits.py`, and `tests/integration/test_agent_runtime.py`:
  deterministic provider, runtime, persistence, deadline, validation, and non-mutation coverage.
- `frontend/src/components/Timeline.test.tsx`: sanitized retry-message coverage.

## Retry architecture

Each logical model request may make at most three HTTP attempts: the initial attempt and two
additional attempts. Only HTTP 500, 502, 503, and 504 are retryable. HTTP 400, 401, 403, 429, and
unknown provider errors fail without retry. HTTP 429 retry is intentionally not enabled because
the retained response metadata is not sufficient to reliably distinguish temporary throttling
from hard quota exhaustion.

Backoff is bounded exponential backoff with jitter and cancellation/deadline checks at no more
than 100 ms intervals. Retries reuse the same immutable request contents. Function responses are
added once before the retry loop, and MCP tools or business actions are never replayed. The
installed `google-genai` 3.9.0 SDK supports per-request `HttpRetryOptions`; every request sets
`attempts=1`, preventing nested SDK and application retry multiplication.

Persisted events now contain only safe fields: logical request ID, attempt number, attempt latency,
HTTP status when available, normalized category, retryability, and final outcome. Raw response
bodies, unrestricted exception strings, request headers, configuration, and credentials are not
persisted or displayed.

## Structured finalization and evidence safety

Evidence gathering remains native `AUTO` function selection over the existing MCP catalog. A
tool-selection response with no function call is only a readiness signal and is never accepted as
the authoritative investigation result.

After evidence coverage is satisfied, the runtime creates a separate Gemini request with no tools,
`application/json`, and a provider-compatible schema matching `InvestigationOutput`. The request
contains only canonical identifiers, deterministic reconciliation and supported financial claims,
duplicate-payment findings, masked supplier-bank comparison results, evidence and policy
references, allowed actions, and explicit evidence limitations. Local Pydantic and deterministic
evidence validators remain authoritative. Invalid enums, missing fields, unsupported evidence,
unsupported financial values, and unsupported actions are rejected. `MAX_TOKENS` is explicitly
treated as truncation. One schema-constrained repair is allowed; no repeated repair loop exists.

No proposal or business mutation is created after a failed or cancelled investigation. Existing
approval freshness, digest, session, evidence-version, and transactional execution checks are
unchanged.

## Token and usage accounting

The 24,000 reported-token run limit is unchanged. Logical model calls and provider HTTP attempts
are separate metrics. Successful response usage is accumulated exactly when reported. If a retry
attempt fails without usage metadata, or a successful response omits usage, persisted
`reportedTokens` is `null`, `knownReportedTokens` retains the known subtotal, and
`reportedUsageComplete` is false. Unknown consumption is therefore not represented as confirmed
zero.

A deterministic fixture comparing the former repeated-history/repair shape with the new compact
final context measured:

- Before: 13,708 UTF-8 JSON bytes.
- After: 449 UTF-8 JSON bytes.
- Reduction: 96.7%.

This is a deterministic structural measurement, not a live Gemini token measurement or a promise
of a 96.7% production token reduction. Actual RO-03 savings remain unverified until the owner runs
the manual retest.

## Automated verification

- Backend non-live regression: **108 passed** (`pytest -m "not live_provider"`). Baseline was 95;
  13 deterministic reliability tests were added.
- Backend lint: **PASS** (`ruff check backend tests`).
- Frontend tests: **5 passed**. Baseline was 4; one retry-message test was added.
- Frontend TypeScript/build: **PASS** (`tsc -b` and Vite production build).
- Frontend lint: **PASS** (`eslint .`).
- Backend health after restarting only the affected one-worker ResolveOps process: `{"status":"ok"}`
  at `127.0.0.1:8001`.
- Frontend availability: HTTP 200 at `127.0.0.1:5173`.
- ResolveOps PostgreSQL remained healthy; all AgentScope containers were left untouched.

The deterministic coverage includes all requested categories: transient success after HTTP 503,
retry exhaustion, permanent-error no-retry, cancellation during backoff, overall deadline,
single MCP execution, single function-response history entry, sanitized persistence, credential
redaction, expected constrained schema, invalid enum/missing field rejection, compact mandatory
evidence, malformed/truncated response handling, cumulative usage/retry metrics, and no mutation
after failure or cancellation.

## Remaining limitations

- Historical exact 5xx codes and raw provider response details cannot be recovered because the old
  event schema did not retain them.
- HTTP 429 is fail-fast rather than retried; this deliberately avoids converting hard quota
  exhaustion into repeated calls.
- Live Gemini behavior and live token savings are intentionally unverified.
- Manual Test 09 and the remaining owner QA cases remain pending. No human test status was changed.

## Owner instructions: retry RO-03 once

1. Open `http://localhost:5173` and select RO-03.
2. Confirm there is no active investigation, then start exactly one new investigation.
3. Do not retry again automatically. Record the investigation ID, terminal status, logical model
   calls, provider attempts/retries, reported-token completeness, known/reported token totals, and
   any sanitized provider-attempt event.
4. Verify the result cites retrieved evidence, uses deterministic financial values, and creates at
   most an inert proposal requiring human approval. Do not approve or execute it as part of this
   retest.
5. Supply the recorded result for independent assessment before continuing manual QA or Prompt 6.

## Acceptance criteria

| Criterion | Result | Evidence |
| --- | --- | --- |
| P01 — bounded provider retries | PASS | Three-attempt ceiling; retryable 500/502/503/504 tests pass. |
| P02 — permanent errors | PASS | HTTP 400 test confirms one attempt and fail-fast behavior. |
| P03 — cancellation/deadline | PASS | Backoff cancellation and overall timeout tests pass. |
| P04 — no duplicate tools/mutations | PASS | Request-history, single-MCP, and failed-run non-mutation tests pass. |
| P05 — sanitized diagnostics | PASS | Safe attempt fields persist; raw bodies and exception text are excluded. |
| P06 — constrained finalization | PASS | Tool-free JSON/schema configuration is asserted deterministically. |
| P07 — evidence/financial correctness | PASS | Existing local evidence and deterministic invariant validators remain green. |
| P08 — compact final context | PASS | Required compact fields retained; deterministic size reduced 13,708 to 449 bytes. |
| P09 — usage accounting | PASS | Known subtotal, completeness flag, logical calls, attempts, and retries are distinct. |
| P10 — existing regressions | PASS | Complete non-live backend suite: 108 passed; frontend: 5 passed. |
| P11 — reliability tests | PASS | All deterministic provider, runtime, persistence, and UI tests pass. |
| P12 — QA evidence/state preserved | PASS | No reset/deletion; no human test status changed. |
| P13 — no live/manual automation | PASS | No Gemini call, browser automation, or automated manual QA performed. |
| P14 — AgentScope/credentials protected | PASS | AgentScope untouched; redaction tests pass; no sensitive values are logged. |
| P15 — ready for RO-03 retest | PASS | Backend health OK and frontend HTTP 200 after affected backend restart. |

**CONDITIONAL GO — RELIABILITY PATCH IMPLEMENTED. MANUAL RO-03 RETEST REQUIRED. PROMPT 6 REMAINS BLOCKED.**
