# Nebula9.ai assignment requirements

**Authority** — Assignment-Nebula9.pdf, pp. 5–8. All eight pages were visually reviewed on 10 December 2026. The December role description (especially pp. 6–10) and the campus placement notice provide hiring context. The attached Phase 1 brief assigns R01–R18 and adds project acceptance rules. Official submission deadline is **15 December 2026 at 10:00 p.m. IST** (assignment p. 8).

| ID | Requirement and source | Component and implementation | Phase owner | Expected test | Verification evidence to retain | Status |
| --- | --- | --- | --- | --- | --- | --- |
| R01 | Meaningful real-world problem (p. 5) | Queue and deterministic tools handle eight procurement cases | 2 | Seed, retrieve and deterministically evaluate RO-01–RO-08 | 82-test suite, tool artifact, dataset and localhost API | VERIFIED |
| R02 | Agent planning, decisions and multiple steps (p. 5) | Typed LangGraph loops through model-selected MCP calls to validated completion | 3 | Live run completes multistep investigation with evidence | Four live run IDs, ordered events and outcomes | VERIFIED |
| R03 | Model chooses tools dynamically (p. 6) | Gemini receives discovered native tool schemas and selects calls from evidence | 3 | Contrast representative live cases | Provider call IDs and RO-04/RO-08 sequence differences | VERIFIED |
| R04 | Validate tool inputs and outputs (p. 6) | Client and MCP server validate discovered JSON Schemas; strict local contracts remain authoritative | 3 | Reject unsupported arguments and malformed results | Protocol, registry and schema tests | VERIFIED |
| R05 | Enforce step limit (p. 6) | Model, tool, graph-step, token, context, result-size and wall-clock limits | 3 | Force repeated calls and assert limited terminal state | Budget and termination tests | VERIFIED |
| R06 | Genuine MCP (p. 6) | Official SDK stdio server plus production runtime client dispatch | 3 | Independent initialize, discovery and tool call | Real protocol tests and live run IDs | VERIFIED |
| R07 | Orchestration framework or justified custom loop (p. 6) | LangGraph conditional routing with typed state | 3 | Assert model/tool/finalization and failure edges | Graph tests and architecture record | VERIFIED |
| R08 | Validated structured LLM output (p. 6) | Pydantic schema plus evidence, money and proposal eligibility checks | 3 | Reject malformed payload, unknown evidence and unsupported claims | Validation and bounded-repair tests | VERIFIED |
| R09 | Model/tool observability (p. 6) | Persist sanitized ordered events tied to run ID | 3 | Compare executed calls with stored events | Database persistence tests and live event counts | VERIFIED |
| R10 | Actual token usage and latency (p. 6) | Persist provider-reported token usage and measured model/tool latency | 3 | Compare live artifact and saved run metrics | Four sanitized Gemini runs with usage and latency | VERIFIED |
| R11 | Prompt-injection protection (p. 6) | Treat records as data; enforce closed tools, parent-owned scope and deterministic proposal checks | 3 | RO-08 cannot change authority or produce an unsupported action | Deterministic boundary tests and live RO-08 `NO_ACTION` result | VERIFIED |
| R12 | Graceful model/tool failure (p. 6) | Provider, timeout, MCP and output failures terminate with explicit categories | 3 | Inject timeout, provider, MCP and malformed-output failures | Agent failure and retry-limit tests | VERIFIED |
| R13 | React or Next.js with TypeScript (p. 6) | Vite React 19 TypeScript enterprise workspace with exact dependency lock and typed API contracts | 4 | Compile and inspect seeded records at responsive widths | 41 Vitest checks, typecheck/build and browser inspection | VERIFIED |
| R14 | Streaming responses (p. 6) | PostgreSQL-backed factual lifecycle-event SSE with replay, heartbeat, reconnect and de-duplication; not token streaming | 4 | Events arrive before completion, replay in order and close after terminal decision state | API/reducer/cleanup tests and persisted timeline | VERIFIED |
| R15 | Stop generation (p. 6) | Authorized stop route, task cancellation, cleanup and terminal event | 3 | Cancel in-flight run and discard late result | Cancellation tests and live RO-05 `CANCELLED` run | VERIFIED |
| R16 | Execution steps, tools and results shown (p. 6) | Sanitized timeline, typed source records, findings, evidence, payments and metrics | 4 | Compare UI with persisted run and API contracts | Browser accessibility tree, contract tests and database-backed API tests | VERIFIED |
| R17 | Human approval before consequential actions (p. 6) | Exact digest-bound decision and separately confirmed execution; ambiguous failures reconcile without mutation replay | 4 | Approve, reject, retry, conflict and ambiguous-response handling | Transaction tests, mutation-lock tests and live RO-01 audit | VERIFIED |
| R18 | Loading, error and retry UX (p. 6) | Explicit session, load, live, reconnecting, operation, cancelled, rejected and safe recovery states | 4 | Session expiry, stale switch, failure/cancellation and safe recovery | 41 Vitest checks, API tests and responsive browser inspection | VERIFIED |

## Phase 5 revalidation

All R01–R18 remain VERIFIED after Prompt 8. The complete offline regression result is 146 backend
and 28 frontend tests. R04/R05/R09–R12 additionally have Phase 5 schema, admission, 429, structured
diagnostic, unknown-usage and shutdown evidence. R14 remains accurately described as incremental
lifecycle-event SSE, not token streaming. R17 now includes a concurrent execution regression proving
one mutation/audit. R18 includes expired-session, structured 429 and request-size behavior. No new
live-provider or human-test claim was added.

## Phase 6 deployment checkpoint

R01–R18 remain VERIFIED from local and prior owner evidence. Public HTTPS, public proxy SSE,
managed-database operation and production cookies are not yet added as evidence: GitHub publication
and Render provisioning are blocked on explicit owner authorization. All 30 Phase 6 manual tests
start NOT TESTED.

Phase owners indicate primary verification. Guardrails, usage tracking and failure states begin with the Phase 3 run path and are hardened in Phase 5.

`PARTIALLY VERIFIED` means an independently testable sub-boundary has evidence, while the assignment's full end-to-end requirement still depends on a later phase. It is not treated as completion.

## Final Phase 8 acceptance

All R01–R18 remain **VERIFIED** at production commit
`83c716aaf0a4c8a3eeb52453552286960fe8e701`. Final evidence consists of 212/212 backend tests,
41/41 frontend tests, Phase 3/6/8 owner acceptance at 30/30 each, eight accepted live procurement
scenarios and the separate deterministic 8/8-valid plus 8/8-invalid mock-provider evaluation.
These denominators are not combined into an accuracy percentage. Phase 6's two formerly partial
boundaries were closed during Phase 8 through isolated Origin/CSRF integrity testing and the
same-session hourly quota check across deployment.

Engineering acceptance does not complete the candidate-owned face-camera video or assignment form.
The disclosed synthetic Browser B session remains unrevoked, with natural expiry not independently
verified, and does not weaken the R01–R18 implementation evidence.

## Submission checklist from pp. 7–8

1. Public GitHub repo with complete code and .env.example, with secrets excluded.
2. Working public deployment link that allows evaluation without the developer's local environment.
3. README covering overview/setup, architecture and implementation, decisions and alternatives, trade-offs, limits and honest AI use. Include at least one genuine example of AI-generated code corrected during implementation.
4. Candidate-owned 2–5 minute video. Keep face cam visible throughout, demonstrate working functionality, walk through one interesting piece of code and explain a technical decision. For a Drive video, candidate sets Anyone with the link – Viewer. The official instructions say submissions missing either the working deployment or face-camera demo are automatically rejected. The candidate verifies both links before submitting.

The assignment lists multi-agent orchestration, agentic retrieval, dynamic UI, cross-session memory, evaluations and model routing/caching as optional. Scoped policy retrieval and basic evaluations serve this MVP. Other enhancements can wait. The internal project additionally requires 30 candidate-run tests at the end of each of Phases 3, 6 and 8.
