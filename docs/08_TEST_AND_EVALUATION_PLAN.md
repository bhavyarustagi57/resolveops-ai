# Test and evaluation plan

| Layer                        | Planned checks and evidence                                                                                                                                                                                                                                    |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Pytest unit                  | Exact Decimal results, multiple receipts, missing evidence, invalid currency, no double count, duplicate signals, strict schemas, action eligibility and budget counters                                                                                       |
| Deterministic business tools | PostgreSQL-backed retrieval, reconciliation for RO-01–RO-08, duplicate/payment classification, masked-bank comparison, lexical policy retrieval, evidence validation, schema export, generic failures and ground-truth exclusion                               |
| PostgreSQL integration       | Migrate a clean database, seed idempotently, verify two-session isolation, active-run uniqueness, replay, simultaneous decisions, rollback, stale approval, expiry and restart recovery                                                                        |
| Protocol integration         | Real subprocess handshake, schema discovery, valid/invalid results and scope restrictions; no direct function substitutes for acceptance evidence                                                                                                              |
| Agent regression             | Test deterministic graph behavior with clearly labeled fixtures for failures and edge cases. Separately run the chosen live model against all eight fixtures, retaining sanitized IDs, tool order, validated findings, errors, actual usage and elapsed times. |
| Vitest and Playwright        | Event reducer ordering and duplicate suppression, error rendering, keyboard flow, mobile layout, stop, retry, approve/reject and audit persistence                                                                                                             |
| Adversarial and reliability  | Synthetic untrusted notes, disallowed tool names, foreign session IDs, malformed output, repeated tools, timeout, quota failure, disconnect, delayed model result, races and resource exhaustion                                                               |
| Deployment smoke             | Health and readiness, public HTTPS, evaluator access without a key, incremental SSE delivery, actual model invocation, stop, persistence across reload/restart, recovery and quotas                                                                            |

For live evaluation, record fixture version, model ID, Git revision, tool sequence, final outcome, evidence quality and any unsuccessful runs. Grade factual findings, evidence references, deterministic money and correct/no action separately. Require zero unauthorized writes and cross-session reads. Require distinct useful tool selections for at least two contrasting fixtures and live evidence of actual calls. Record token/latency distributions where data exists. Report unavailable metrics explicitly. Rerun failures to measure repeatability, with initial failures preserved.

## Human gates

| Gate    | Target                                                                                                    | Scope                                                                                                                                    | Required evidence                                    |
| ------- | --------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| Phase 3 | Minimal browser interface planned at localhost on port 5173 with an API proxy. Record actual URL at gate. | 30 tests covering seeded cases, live MCP traces, streaming, cancel, approvals and persistence                                            | Candidate results and failed run IDs                 |
| Phase 6 | Actual publicly reachable HTTPS deployment URL to be captured after deployment                            | 30 tests covering regression from a clean session, independent browser sessions, cold start, hosting behavior, all case paths and writes | Candidate results, deployment revision and test date |
| Phase 8 | Actual final public URL and matching Git revision                                                         | 30 tests covering final regression, public readiness, submission links, mobile and keyboard, known limitations and trace honesty         | Candidate results and release evidence               |

Each gate must deliver 30 executable tests using the then-current URLs and fixture IDs, with prerequisites, exact steps, expected results, explicit failure conditions and a result field. No human gate is complete until the candidate performs it. Use RO-01 through RO-08 as fixture labels. Reserve separate clean sessions for rerunning write cases and cross-session checks. For cancellation, provide a reproducible delayed/test-only stub in local automation and use a genuine in-flight run for public manual tests.

Prompt 3 increased the automated suite from 26 to 66 tests. Prompt 4 adds real MCP protocol,
LangGraph, provider-contract, persistence, budget, validation, redaction and safe-JSON compatibility
coverage. The final Prompt 4 verification count belongs in
`PHASE_03_PART_01_REPORT.md`; a passing count does not replace any of the three candidate-run
30-test gates.

The deterministic execution artifact remains explicitly non-agent evidence. Prompt 4's separate
`artifacts/live-agent/phase-03-part-01.json` records four real Gemini investigations over the
production LangGraph and MCP stdio path. Controlled-provider tests are labeled deterministic and
exercise all eight fixtures without spending provider quota. Live evaluation covers RO-01,
RO-02, RO-04 and RO-08 and retains initial unsuccessful attempts in the database rather than
silently replacing them with mocks.

## Phase 7 offline evaluator

Prompt 10 adds `resolveops-procurement-v1`, a versioned eight-scenario dataset, and the reproducible
`evaluations.offline` runner. It evaluates eight valid mock-provider outputs and eight plausible
invalid outputs through the production agent, schema, deterministic evidence, material coverage,
typed finance, action and bounded-repair gates. Results are written as structured JSON with explicit
denominators. This mode makes zero network/provider calls and is not reported as live-model accuracy.

```powershell
.\.venv\Scripts\python.exe -m evaluations.offline --output evaluations/results/phase7_prompt10.json
```

The complete methodology, requirement traceability and evidence limitations are in
`docs/33_EVALUATION_FRAMEWORK.md`. Final owner results are Phase 3 30/30, Phase 6 30/30 and Phase 8
30/30. The formerly missing production Origin and hourly-quota observations were completed during
Phase 8. Automated regression remains a separate population at 212 backend plus 41 frontend tests;
the deterministic 8-valid/8-invalid evaluator is not a live Gemini accuracy measurement.

Prompt 5 raises the backend total from 82 to 95 passing tests. New coverage includes lifecycle
APIs, SSE replay/session scope, active cancellation, exact approval, rejection, stale/tampered and
foreign proposals, concurrency locking, idempotent execution, rollback, audit persistence, and
frontend reducers/controls. Vitest has 4 passing tests; TypeScript, ESLint, Prettier and the Vite
production build pass. Real browser/API evidence covers RO-01 approval/execution, RO-04 missing
evidence, and RO-05 confirmed cancellation. These automated results do not complete the 30-case
candidate gate in `qa/PHASE_03_MANUAL_QA.md`.
