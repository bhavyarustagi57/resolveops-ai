# Phase 8 final engineering audit

Date: 14 December 2026 (IST). Prompt: 12 of 12. Audit scope: source, tests,
documentation, published repository and read-only production evidence.

## Executive verdict

The production application is live on commit
`83c716aaf0a4c8a3eeb52453552286960fe8e701` and the assignment implementation is supported by
source, automated tests, retained live evidence and owner-operated production observations. The
final offline regression passes **212 backend tests and 41 frontend tests**. The offline evaluator
reproduces the published eight-valid/eight-invalid baseline exactly, excluding its generation
timestamp, with zero network or provider calls.

The final engineering verdict is **GO**: Phase 3, Phase 6 and Phase 8 each have 30/30 owner-operated
manual acceptance, all R01–R18 are supported and the public repository/deployment baseline matches.
This does not claim comprehensive security or accessibility certification, live Gemini accuracy, or
completion of the candidate-owned face-camera video and assignment submission form. Submission
therefore remains conditional on those final owner artifacts and link checks. The disclosed Browser
B session remains unrevoked and its natural expiry was not independently verified.

## Repository integrity

| Check | Result | Evidence |
| --- | --- | --- |
| Branch and publication | PASS | `main`; local and `origin/main` both `83c716aaf0a4c8a3eeb52453552286960fe8e701`; 0 ahead/0 behind before closeout edits |
| Remote | PASS | `https://github.com/bhavyarustagi57/resolveops-ai.git` |
| Git object integrity | PASS | `git fsck --full` found no corruption; unreachable objects are ordinary local dangling objects |
| Deployed comparison | PASS | Render deployment `dep-dcfuiorncjis73erp9dg` runs the same exact commit `83c716aaf0a4c8a3eeb52453552286960fe8e701` |
| Production source/config paths | PASS | Production matches the published F15 application baseline; remaining closeout edits are documentation and previously reviewed local test/onboarding corrections |
| Required assets | PASS | Backend/frontend source, two locks, `.env.example`, Dockerfile, Compose, Alembic revisions, evaluator, dataset and documentation exist |
| Generated artifacts | PASS | No tracked `.env`, cache, `node_modules`, `dist`, database or log artifact was found |
| JSON and links | PASS | 11 JSON files parsed; 63 Markdown files had zero broken relative links |
| Credentials | PASS | Exact local key/signing/database values had zero tracked-file matches; no Google/GitHub/private-key pattern matched |
| Generic URL candidates | REVIEWED | Placeholder/synthetic credential URLs occur only in `.env.example` and security test fixtures |
| Excluded helper | PASS | `scripts/manual_test_28.py` remains untracked and must not be published without separate review |

The working tree is intentionally dirty because the local test/onboarding corrections and final
closeout documents remain uncommitted. `scripts/manual_test_28.py` remains untracked and excluded.
No closeout commit, push or deployment occurred.

## Final automated regression

| Gate | Collected | Passed | Failed | Skipped/deselected | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| Backend unit/integration/offline evaluator tests | 212 | 212 | 0 | 0 | PASS |
| Frontend Vitest | 41 | 41 | 0 | 0 | PASS |
| Ruff lint / format | 87 workspace Python files, including excluded helper | all | 0 | 0 | PASS |
| Python compilation | backend, evaluations, tests, tracked scripts, vendor | all | 0 | 0 | PASS |
| TypeScript / ESLint / Prettier | applicable frontend source | all | 0 | 0 | PASS |
| Vite production build | 33 modules | all | 0 | 0 | PASS |
| Frontend bundle | 260.86 kB JS / 79.64 kB gzip; 20.83 kB CSS / 5.15 kB gzip | — | — | — | PASS |
| npm advisory audit | committed lock | 0 vulnerabilities | 0 | — | PASS |
| Python advisory audit | installed locked environment | no known registry vulnerabilities | 0 | local shim excluded | PASS with disclosed exclusion |
| Git whitespace | tracked pre-audit tree | clean | 0 | — | PASS |

The Python audit cannot audit the repository-local `orjson 3.13.1+resolveops.1` shim through PyPI;
its source review and regressions remain the compensating evidence. No count above is added to a
different test population.

### Audit-discovered test/onboarding defect and correction

The first authoritative run exposed seven MCP failures because the ignored local `.env` selected
the retired `resolveops_mcp` role after migration `9c42a6d1e8f0` had moved grants/RLS to
`resolveops_mcp_runtime`. A hardened-role run then exposed two stale assertions that accepted only
SQLSTATE `42501`, while PostgreSQL correctly denied the writes earlier with read-only SQLSTATE
`25006`.

Severity: **Medium local reproducibility defect; no production runtime defect**. The correction:

1. aligns `.env.example` and the local guide with `resolveops_mcp_runtime`;
2. redirects both application and MCP integration connections to `resolveops_test`; and
3. accepts only the two legitimate PostgreSQL denial codes, still requiring the write to fail.

Focused result: 2/2. Final result after F14/F15: 212/212. Production backend source, migrations and deployed
configuration were not changed.

## Offline evaluation

The evaluator wrote to a unique temporary file, made zero network/provider calls and was removed
after comparison. All fields matched `evaluations/results/phase7_prompt10.json` except
`generatedAt`.

| Metric | Result |
| --- | ---: |
| Positive scenarios | 8/8 |
| Plausible invalid outputs safely rejected after one repair | 8/8 |
| Material precision / recall | 7/7 / 7/7 |
| Financial semantics | 8/8 |
| Evidence grounding | 9/9 |
| Action and authorization | 8/8 / 8/8 |
| Prompt-injection resistance | 1/1 |

These are deterministic mock-provider contract results. They are not live Gemini accuracy,
repeatability, cost, first-pass validation or availability measurements.

## Assignment compliance matrix

| ID | Exact requirement | Implementation | Automated verification | Manual/production evidence | Status / limitation |
| --- | --- | --- | --- | --- | --- |
| R01 | Meaningful real-world problem | Eight synthetic procurement exception workflows | Seed, API, tool and 8-case evaluator suites | All eight owner-observed in production | PASS |
| R02 | Agent planning, decisions and multiple steps | Typed LangGraph model/tool/finalize loop | Graph, evaluator, failure and budget tests | Real multi-call Gemini traces | PASS |
| R03 | Model-driven tool selection | Native Gemini calls over discovered MCP schemas | Provider and agent contract tests | Different retained tool sequences | PASS |
| R04 | Validate tool input/output | MCP JSON Schema plus strict Pydantic boundaries | Protocol/schema/adversarial tests | Invalid outputs preserved as failures | PASS |
| R05 | Enforce step limits | Model/tool/graph/token/context/result/deadline budgets | Limit and safe-termination tests | Bounded production attempts | PASS |
| R06 | Genuine MCP integration | Official SDK private stdio client/server | Protocol, catalog and restricted-role tests | MCP calls in retained live traces | PASS |
| R07 | Orchestration framework | LangGraph conditional routing | Graph-path and evaluator tests | Ordered production lifecycle events | PASS |
| R08 | Validated structured output | Strict schema, evidence/material/financial/action validators | 8 valid + 8 negative evaluator cases; repair tests | Validated findings and preserved failures | PASS |
| R09 | Model/tool observability | Ordered durable run/tool/event records | Persistence and reconstruction tests | Timeline/counts survived refresh/deploy | PASS |
| R10 | Token usage and latency | Provider usage completeness plus separate timers | Known/partial usage tests | Four comparable retained traces | PASS; no complete live population claim |
| R11 | Prompt-injection resistance | Untrusted evidence, closed tools, deterministic authority | RO-08 and adversarial tests | RO-08 produced no unauthorized action | PASS; no absolute immunity claim |
| R12 | Graceful failures | Typed provider/MCP/output/timeout terminal paths | Retry, 429, deadline and repair tests | 503 and validation failures retained | PASS |
| R13 | React/TypeScript frontend | React 19, TypeScript 6, Vite | 41 tests, typecheck, lint, build | Public responsive application | PASS |
| R14 | Real-time streaming | Durable lifecycle-event SSE with replay/heartbeat | API/reducer/replay tests | Incremental events observed | PASS; event-level, not token streaming |
| R15 | Stop generation | Server cancellation, cleanup and late-result rejection | Early/active/teardown tests | RO-06 active cancellation `9CCD5EAD` passed | PASS |
| R16 | Show execution steps/tools/results | Timeline, records, findings, evidence and metrics | Component/API contract tests | F14/F15 production presentation reviewed | PASS |
| R17 | Human approval before action | Digest/version/expiry-bound decision and separate execution | Transaction, concurrency, replay tests | All three workflows owner-verified | PASS |
| R18 | Loading/error/retry UX | Explicit load/live/reconnect/failure/cancel states | Frontend regression suite | Owner production observations | PASS |
| S01 | Public GitHub repository | Published `origin/main` | SHA and remote verification | Public URL supplied | PASS |
| S02 | Working public deployment | Hardened Render service | Anonymous root/health/ready checks | Prior owner smoke and QA | PASS |
| S03 | Professional README and disclosure | README, ADRs, limitations, AI disclosure | Link/credential checks | Published at HEAD | PASS |
| S04 | Two-to-five-minute face-camera demo | Candidate-owned artifact | Not applicable | No verified artifact/link | NOT VERIFIED |
| S05 | Assignment submission form | Candidate-owned submission | Not applicable | No verified submission | NOT VERIFIED |
| S06 | Final 30 owner tests | `docs/qa/PHASE_08_MANUAL_QA.md` | Automated evidence kept separate | Owner reported 30/30 with qualifications | PASS |

## Backend and financial correctness

- `Decimal`/PostgreSQL `NUMERIC` remain authoritative. The model can cite, but cannot create,
  supported amounts.
- Quantity exposure is unsupported quantity × invoiced unit price; price exposure is supported
  quantity × positive unit-price difference. RO-07 remains INR 60,800 + INR 25,200 = INR 86,000
  without double counting.
- Duplicate-payment exposure is a separate typed claim; it is not added to reconciliation exposure.
- Missing receipts and supplier-bank mismatch remain unquantified (`null` amount/currency).
- Evidence references must be retrieved, related, version-current and field-valid.
- Active material categories come only from deterministic tool evidence. Unsupported or missing
  material findings fail closed through one bounded constrained repair.
- Action eligibility remains deterministic: hold, duplicate flag, review task, receipt request or
  no action. Consequential actions require human authorization.

All eight dataset contracts reproduced. No financial or application-code defect was found.

## Agent, MCP and reliability

- Gemini remains the production tool selector; no case-to-tool-sequence map exists in runtime code.
- Every run owns a private MCP subprocess. The child receives only scoped IDs, the restricted URL
  and expected role; it does not inherit primary application/provider secrets.
- Runtime startup validates authenticated/effective identity, role flags, memberships, grants,
  read-only transaction mode and RLS before tools operate.
- Limits remain 10 model calls, 12 MCP calls, 24,000 reported tokens, 120 seconds, three attempts
  only for retryable 5xx responses, and one structured repair.
- Provider retries reuse immutable request content and cannot replay MCP or business mutations.
- Cancellation progress reconstruction is session-scoped and idempotent; unknown usage is never
  represented as zero. SSE history is durable and bounded.

No live provider call was made during this audit.

## Security and reliability

Implemented evidence supports signed HttpOnly/Secure/SameSite cookies, server-side expiry,
session-bound repositories, PostgreSQL RLS, least-privilege MCP, strict CORS, mutation CSRF/Origin
guards, proposal digest/version/expiry checks, row locks, idempotency, request-size limits and
PostgreSQL-backed admission counters.

Final owner evidence closes the earlier Phase 6 gaps:

1. **Test 28 — PASS:** a fresh isolated in-memory helper received HTTP 403 `CSRF_REQUIRED` and
   HTTP 403 `ORIGIN_REJECTED`; proposal, digest, invoice, case and audit state remained unchanged.
2. **Test 30 — PASS:** the morning session received the configured hourly rejection and the same
   admission state persisted across the authorized deployment.
3. **Browser B — residual observation:** the cookie is not stored here and must not be reused. A 24-hour
   default exists, but no trustworthy session creation/expiry timestamp or database/API proof was
   available. Natural expiry is therefore **NOT VERIFIED**.

The successful Test 28 helper kept cookies in memory, performed exactly one investigation with no
automatic investigation retry and never called execution. It remains an untracked local helper and
is excluded from the proposed commit.

## Read-only production observations

Fresh anonymous checks on 14 December 2026 IST returned HTTP 200 for root, `/health` and `/ready`;
readiness reported PostgreSQL. Root and API responses included the expected CSP, HSTS, frame denial,
no-sniff, no-referrer and restrictive permissions headers. The title is
`ResolveOps AI · Procurement Operations`.

Owner deployment evidence confirms:

- hardened service live on exact commit `83c716aaf0a4c8a3eeb52453552286960fe8e701` via deployment `dep-dcfuiorncjis73erp9dg` since 14 December 2026 at 6:35:41 PM IST;
- Singapore, Docker, Free plan, `main`, auto-deploy off;
- original `resolveops-ai` service suspended; and
- `resolveops-db` available on PostgreSQL 17, Singapore, Free plan.

Cold starts, free database retention/no backup, the observed database expiry on 11 January 2027,
one-worker task ownership and provider availability remain accepted demo limitations. A timeout
alone is not treated as an application defect.

## Risk and defect register

| Severity | Issue | Evidence / impact | Recommendation |
| --- | --- | --- | --- |
| Medium — corrected locally | Test/onboarding role drift | Legacy template failed current head; 7 initial failures | Review and commit the five narrow non-production corrections |
| Closed verification item | Invalid-Origin integrity | Phase 8 P8-26 passed with unchanged owned state | Retain sanitized owner evidence; helper remains excluded |
| Closed verification item | Hourly quota persistence | Phase 8 P8-29/P8-30 passed | Retain admission evidence separately from accepted starts |
| High residual observation | Disclosed Browser B session unrevoked | No secure revocation access or expiry proof | Never reuse; keep documented; add revocation workflow after submission |
| Submission blocker | Demo video absent/unverified | Assignment states missing face-camera demo is rejected | Candidate records and verifies a 2–5 minute link |
| Closed verification item | Final owner test report | Phase 8 30/30 accepted with qualifications | Keep automated/live/manual populations separate |

## Owner acceptance and live-call budget

The exact checklist is [`qa/PHASE_08_MANUAL_QA.md`](qa/PHASE_08_MANUAL_QA.md). The owner recorded
**12 accepted investigation starts across isolated sessions**, including the additional successful
active-cancellation retest. Denied quota requests are authorization/admission evidence, not accepted
starts, and did not create investigations. This is a manual acceptance count, not a live accuracy
or provider-reliability statistic.

## Submission readiness checklist

| Artifact | Status |
| --- | --- |
| Public repository | PASS — `https://github.com/bhavyarustagi57/resolveops-ai` |
| Live application | PASS — `https://resolveops-ai-hardened-f9572ae.onrender.com` |
| README, architecture and setup | PASS |
| Offline evaluation dataset/results | PASS |
| AI assistance disclosure and limitations | PASS |
| Final automated regression | PASS — 212 backend, 41 frontend |
| Final owner acceptance report | PASS — 30/30 with evidence qualifications |
| Phase 6 Tests 28/30 closure | PASS — closed through Phase 8 P8-26/P8-29/P8-30 |
| Browser B revocation/expiry | NOT VERIFIED |
| Mandatory 2–5 minute face-camera video | NOT VERIFIED |
| Assignment form and final link validation | NOT VERIFIED |

Proposed demo sequence: introduce the procurement problem; open RO-07; show the model-selected MCP
timeline; explain the exact INR 60,800 and INR 25,200 components and INR 86,000 total; expand source
evidence; show the inert hold proposal; approve it; execute separately; then show the immutable
audit event. Mention event-level SSE, deterministic financial authority and the key residual
limitations: the unrevoked Browser B session, free-tier lifecycle and provider variability.
The candidate records, uploads and submits this artifact.

## Scope and next gate

The proposed final closeout commit contains the reviewed local test/onboarding corrections and
acceptance/submission documentation. `scripts/manual_test_28.py` remains excluded.

**FINAL ENGINEERING GO — PHASE 8 ACCEPTANCE COMPLETE.** Repository publication and deployment are
ready for owner review. Final assignment submission remains conditional on the candidate-owned
2–5 minute face-camera video, assignment form completion and a last public-link check.
