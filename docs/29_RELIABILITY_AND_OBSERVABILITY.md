# Reliability and observability

## Execution guarantees

- A logical Gemini request has at most three provider attempts with nominal 2 and 4 second
  backoffs, ±20% jitter, SDK retries disabled, cancellation checks and the existing 120-second run
  deadline. HTTP 429 and permanent credential/request errors are not retried; retryable 5xx errors
  exhaust safely.
- Model/tool/step/context/result and 24,000 reported-token budgets remain unchanged. Retries occur
  inside a logical model call and cannot repeat an MCP response, business mutation or conversation
  entry.
- Finalization remains schema-constrained with one schema-constrained repair. Financial claims,
  material finding coverage and evidence references remain deterministic gates.
- User cancellation is `CANCELLED_BY_USER`. Process shutdown now writes `INTERRUPTED` with
  `PROCESS_SHUTDOWN`; startup recovery writes `PROCESS_RESTART`. Neither path resumes an action.
  Each run owns one MCP subprocess, which the runtime closes on completion, failure or cancellation.

## Sanitized diagnostics

HTTP responses carry `X-Request-ID`. A valid caller identifier is echoed; otherwise the server
generates one. `resolveops` operational logs are JSON and allowlist identifiers, lifecycle states,
attempt/retry counts, sanitized provider status/category, tool outcome, latency, known tokens,
usage completeness, validation/terminal category and HTTP metadata. Unknown fields—including raw
prompts, API keys and raw provider bodies—are dropped.

Persisted `run_events` remain the detailed factual trace: logical calls, provider attempts, MCP
outcomes, validation/repair events, usage completeness, cancellation and terminal category. To
investigate a failure, start with the request ID, retrieve the session-authorized investigation,
then inspect ordered persisted events and tool executions. Compare known token subtotals separately
from `usageComplete`; never turn missing provider metadata into zero.

## Token review

The compact finalization context already excludes conversational history and untrusted note bodies.
The preceding unconstrained turn lets the model decide whether more tools are required; removing it
would move that planning decision into hardcoded application logic. No further optimization was
made in Phase 5 because offline correctness tests cannot establish live token savings or provider
behavior. A Phase 7 experiment may compare an explicit model completion signal or compact tool
summaries using identical fixtures, financial validators and live owner-authorized measurements.

## Operational limits

| Setting                                |     Default | Coordination                                 |
| -------------------------------------- | ----------: | -------------------------------------------- |
| `MAX_ACTIVE_DEMO_SESSIONS`             |         100 | PostgreSQL count + advisory transaction lock |
| `SESSION_CREATION_LIMIT` / window      |   20 / 60 s | PostgreSQL timestamp count + lock            |
| `MAX_ACTIVE_INVESTIGATIONS`            |           2 | PostgreSQL run state + lock                  |
| `SESSION_INVESTIGATION_LIMIT` / window | 10 / 3600 s | PostgreSQL timestamp count + lock            |
| `MAX_REQUEST_BODY_BYTES`               |      65,536 | ASGI body-limit middleware                   |
| `SSE_MAX_CONNECTION_SECONDS`           |         180 | Per-connection monotonic deadline            |

Limits return structured HTTP 429 errors where applicable. Their counts and locks are stored in
PostgreSQL rather than process memory, so the design persists admission state across application
restart. Phase 8 owner testing verified the production hourly rejection and its persistence across
deployment using the same morning session. Denied requests were not counted as accepted starts and
did not create investigation work. These are demonstration defaults, not a guaranteed provider
billing ceiling.
