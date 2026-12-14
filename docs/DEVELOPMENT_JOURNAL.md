# Development journal

## 10 December 2026 — Phase 1, Prompt 1

- The task workspace started empty. Initialized a local Git repository on main for the requested foundation. A local repository allows change tracking before the candidate authorizes a commit or public remote.
- Used AI assistance to compare the brief to the official documents, draft the specifications, design the data and run contracts, and cross-check the foundation. No application code was generated in Phase 1. The assignment's required example of a corrected AI-generated implementation belongs in the journal when a genuine example occurs.
- Correction during environment inspection. An initial shell probe ran outside the selected workspace. Repeated it with the exact working directory and confirmed the empty project before initializing Git. Text extraction returned no assignment text. Rendered all eight pages with Poppler, reviewed the images, and confirmed the technical requirements and submission rules directly.
- Selected a one-service deployment and one agent. This keeps cookies and streaming on one site, at the cost of limiting initial scaling. Chose real MCP over stdio in the service container. This proves an independent protocol boundary without exposing an internet-facing tool server. Multiple active runs will be bounded because each owns a subprocess.
- Chose exact arithmetic and deterministic write authorization. This allows the candidate to explain which investigation choices are model-driven and reproduce the application’s money and state changes independently of the model.
- Chose Gemini as the provisional provider and OpenAI as fallback, subject to credential, tool-calling and quota checks. Selected Render as first hosting candidate and Railway as contingency. Pricing and limits were checked in official documentation. Account access and live execution remain unverified.
- Evidence and outstanding checks are in the [Phase 1 report](PHASE_01_REPORT.md). For future journal entries capture date, prompt, affected code, observed problem, exact correction, and a reproducible verification result. Preserve failed attempts if they explain the correction.

## 10 December 2026 — Phase 2, Prompt 2

- Added the project-local uv environment and lock, a digest-pinned PostgreSQL 17.12 Compose service on localhost:5433, Alembic migrations, all planned foundational entities, six fictional policies, eight session-cloned procurement scenarios, a signed-cookie session boundary, row-level read-only MCP access, and versioned FastAPI read APIs.
- AI-assisted seed error and correction. The first seed implementation relied on SQLAlchemy UUID defaults before flush and then tried to insert dependent rows without ORM relationships. PostgreSQL rejected null and out-of-order foreign keys. Allocated parent UUIDs explicitly and flushed each dependency level before its children. The same five integration tests then passed.
- AI-assisted test error and correction. A tampered-cookie test added a second cookie while the original path-scoped valid cookie remained, so the request authenticated and the test reported a false failure. Cleared the client cookie jar before installing the tampered value. The full suite then passed 26/26.
- AI-assisted provider-schema error and correction. The first structured completion schema used Pydantic `extra="forbid"`, which emitted `additionalProperties`; Gemini rejected that field with HTTP 400. Removed the unsupported keyword while retaining local Pydantic validation.
- Live provider evidence was not fabricated. Model discovery authenticated successfully. Gemini 3.8 Flash and 3.7 Flash returned HTTP 503 high-demand errors, and Gemini 2.5 Flash returned HTTP 404 with a provider migration message. Retained these failures rather than presenting them as successful checks.
- AI-assisted provider protocol error and correction. The first result-return attempt used role `tool`, which the selected Gemini endpoint rejected because it accepts `user` and `model` roles. Changed the function-response content to role `user`. The next attempt correctly returned the tool result but allowed the model to request the tool again; set the final turn's function-calling mode to `NONE`. `gemini-3.5-flash-lite` then completed one native tool call, validated arguments, the deterministic result round trip, and a locally validated structured completion. Sanitized evidence records 3,577 ms and 1,274 ms call latency plus provider usage of 89 and 138 total tokens.
- Operational correction. A standalone smoke invocation omitted `PYTHONPATH=backend` and failed locally before contacting Gemini. Corrected the documented invocation and reran it successfully; no credential was printed.
- Verified the actual FastAPI process at `http://127.0.0.1:8001`: health/readiness succeeded, a new database session returned all RO-01 through RO-08 records, RO-01 returned 100 ordered, 100 invoiced, 90 received, and INR 5,000,000, and OpenAPI loaded. The isolated test database also completed an Alembic downgrade-to-base and upgrade-to-head cycle.
- Verified the dedicated PostgreSQL volume by restarting only `resolveops-ai-postgres-1`: the stored demo-session count remained 1 before and after, the container returned healthy, and all five AgentScope containers remained running on their original ports. Final checks passed 26 automated tests, Ruff lint/format, and `pip-audit` with no known vulnerabilities.

## 10 December 2026 — Phase 2, Prompt 3

- Added eleven allowlisted, read-only business tools with strict Pydantic inputs/outputs, server-owned authorization context, transaction-local RLS scope, exact multi-line reconciliation, duplicate/payment classification, masked-bank comparison, lexical policy search, and reusable evidence-reference validation. MCP transport and model-driven selection remain Prompt 4.
- AI-assisted serializer error and correction. The first evidence-record serializer constructed every record-type dictionary before selecting one. Looking up an invoice therefore tried to read invoice-line-only attributes and failed closed as `OPERATIONAL_FAILURE`. Replaced the eager dictionary with a type-selective match so only allowlisted fields for the requested record are accessed. The focused retrieval suite then passed 10/10.
- AI-assisted test execution error and correction. A late boundary-test command launched two integration-test processes concurrently against the same `resolveops_test` database. Their fixture setup/cleanup collided on the unique policy seed, and one new test also omitted its `InvoiceItem` import. Added the import and returned database integration verification to one sequential pytest process; parallel processes are not supported by the current shared-database fixture.
- Credential-handling correction. A sandbox-denied integration run emitted a verbose driver traceback containing the local PostgreSQL application password. The Gemini key was never involved. Immediately rotated the local-only application password and updated the ignored `.env`. The first rotation implementation tried to bind the password in `ALTER ROLE`, which PostgreSQL rejected syntactically; changed it to psycopg's safely quoted `Literal`, reran successfully, and deleted the one-off script. Subsequent database tests ran outside the sandbox with bounded output.
- The original 26 tests and 40 new checks passed together: 66/66. The suite covers all eight deterministic scenario outcomes, exact INR 500,000 and INR 86,000 exposures, multiple receipts, multi-line invoices, absent lines, missing links, currency mismatch logic, strong/possible/legitimate duplicate rules, paid/unpaid states, masked bank limitations, relevant/irrelevant/malicious policy queries, closed schemas, evidence integrity, read-only enforcement, pooled-session isolation, ground-truth exclusion, and existing REST APIs.
- Generated `artifacts/deterministic-tools/phase-02-part-02.json` from actual PostgreSQL-backed calls using the read-only role. It contains no model activity and is labeled `isAgentTrace: false`.

## 11 December 2026 — Phase 3, Prompt 4

- Added an official Python MCP SDK stdio server and client around the existing eleven read-only
  tools. Every investigation owns one subprocess with parent-supplied session/case scope and the
  SELECT-only database role. The agent discovers schemas through MCP and validates both request
  and response boundaries; it never substitutes direct Python calls in the production path.
- Added a typed LangGraph model/tool/finalization loop, a narrow `google-genai` adapter using
  genuine Gemini native function calls, strict evidence-backed output contracts, exact financial
  validation, deterministic proposal eligibility, budgets, ordered sanitized events and
  session-scoped run persistence. Proposals remain inert and no Prompt 5 endpoint was started.
- AI-assisted MCP interface correction. MCP 2.0.0 advertised a `StdioServerParameters` client
  annotation, but the installed runtime required explicitly entering `stdio_client(params)`.
  Switched to that official transport form and the initialize/list/call protocol test passed.
- AI-assisted provider-schema corrections. Gemini rejected the first strict Pydantic-derived
  response schema, and a later form exceeded its accepted schema-state complexity. Reduced only
  the provider-facing schema to a simple structural subset, restored enum constraints it could
  support, and kept local Pydantic/evidence validation authoritative.
- AI-assisted validation corrections. The first financial allowlist did not accept the exact paid
  amount from a strong duplicate result, and the first unknown-exposure contract incorrectly
  rejected a known currency with a null amount. Narrowly allowed the deterministic paid duplicate
  claim and the valid null-amount/known-currency representation; regression tests cover both.
- Live-policy correction. An early RO-08 completion recommended `HOLD_INVOICE` even though exact
  reconciliation showed no discrepancy. Added deterministic action eligibility independent of
  the model. The final live RO-08 run used nine approved read-only tools, reported INR 0.00,
  persisted no proposal, and left the malicious supplier note bounded as untrusted data.
- Test-environment correction. An async test appeared to hang because the Windows sandbox denied
  the event-loop self-pipe, not because of an agent deadlock. Reran the focused tests outside that
  sandbox and obtained 5/5 passes. A one-line Python diagnostic also failed because `async def`
  cannot follow a semicolon; used a temporary script for the diagnostic and removed it.
- Security remediation continued from Prompt 3. Verified the rotated local database credential by
  exercising the database-backed protocol and full suite. Centralized recursive redaction,
  suppressed MCP child stderr from events, kept SQLAlchemy echo disabled, persisted error
  categories instead of raw exceptions, and tested synthetic key/password/URL markers. The
  historical sandbox output is not claimed erased, and the Gemini key was never printed.
- The first dependency audit identified five MCP 2.0.0 advisories and four unfixed native
  `orjson` advisories. Upgraded to MCP 2.2.0. Because LangGraph imports `orjson` and no fixed
  upstream release existed on the audit date, locked a small local standard-library JSON
  compatibility package and added an import regression test. The final audit reports no known
  vulnerabilities and explicitly skips the non-PyPI local package; this is not an upstream
  `orjson` audit claim.
- Completed real Gemini runs for RO-01, RO-02, RO-04 and RO-08. Their final run IDs, tool order,
  measured latency, provider-reported tokens, validated findings and proposal state are stored in
  `artifacts/live-agent/phase-03-part-01.json`. Failed and repaired attempts remain in the database
  as factual engineering evidence.

## 11 December 2026 — Phase 3, Prompt 5

- Added the versioned investigation lifecycle API, PostgreSQL-backed SSE replay, a one-worker task
  manager, server cancellation, exact proposal decisions, deterministic transactional actions, a
  Vite React/TypeScript QA console, and the first 30-case human QA gate. Existing migrations
  already contained the run/proposal/approval/audit fields, so no speculative migration was added.
- AI-assisted SSE correction. The first FastAPI implementation returned an event-response object
  from an async generator shape that the test client could not iterate. Changed the route to yield
  native `ServerSentEvent` objects directly; replay and session-scope tests then passed.
- AI-assisted relational test correction. Initial lifecycle fixtures relied on unflushed parent
  objects. Explicitly flushed/committed dependency levels before inserting runs and proposals.
- AI-assisted frontend dependency corrections. TypeScript 7 conflicted with the pinned lint stack,
  and jsdom 31 required a newer Node engine. Pinned compatible TypeScript 6.0.3 and jsdom 29.1.1,
  retained exact lock entries, and obtained clean type, lint, format, test, build and audit results.
- AI-assisted live cancellation correction. The first browser stop produced `run.failed` because a
  cleanup exception replaced task cancellation. Made persisted cancellation intent win over a
  post-cancel cleanup exception and added a regression that simulates that failure. A second live
  run correctly persisted `CANCELLED`, but the browser remained at reconnecting because its named
  SSE subscriptions omitted `run.cancelled`. Added it as a terminal event, reloaded durable state,
  and verified the visible RO-05 sequence ended at `Run · Cancelled` with no proposal or write.
- UI evidence correction. The purchase-order row originally showed only `INR` because the API
  exposes line items rather than a total. The React component now totals ordered quantity × unit
  price from actual API data and displays INR 50,00,000 for RO-01.
- Verification-command correction. One formatting command was launched from the frontend folder
  with repository-root paths and a nonexistent npm script. Re-ran Ruff from the root and Prettier
  through the installed CLI. The first `uv`/database test attempts also hit sandbox cache/network
  restrictions; reran with explicit local-container access. No application defect was inferred
  from those environment failures.
- Real browser/API evidence covers RO-01 approval and `ON_HOLD` execution, RO-04 missing-receipt
  evidence with unknown exposure, and RO-05 confirmed cancellation. New runs used 18,226 and
  14,533 reported tokens for RO-01 and RO-04. Compared with Prompt 4, one was slightly lower and
  one higher, so no broad token-saving claim is made and relevant evidence was not removed.
- Final automated verification passed 95 backend tests (82 baseline plus 13), 4 frontend tests,
  Python compilation, Ruff, TypeScript, ESLint, Prettier, Vite build, npm audit and pip-audit.
  `pip-audit` again explicitly skipped the non-PyPI local JSON compatibility package. The Gemini
  key scan found zero occurrences outside the ignored `.env`; no secret value was printed.

## 12 December 2026 — Phase 4 Part 1, Prompt 6

- Reconciled the owner's 30 manual checks with the original 30-case checklist instead of treating
  two differently worded sets as interchangeable. Persisted runs corroborated the core scenario,
  financial, cancellation and action outcomes; unmatched and partial manual cases remain explicit.
- Ran the complete offline pre-change baseline once: 132 backend tests and 5 frontend tests passed.
  The first sandboxed database attempt could not connect and was stopped; the authoritative local
  PostgreSQL run passed. No live provider call occurred.
- Replaced the QA-console presentation with an enterprise application shell, genuine overview,
  searchable queue, URL-restored investigation selection, durable event replay, evidence views,
  decision center and global audit history while preserving all server authority.
- Corrected F02 at its backend root. Task cancellation can discard LangGraph's accumulated state;
  finalization now derives only observed cancellation metrics and known usage from stored events.
  In-flight usage stays incomplete and historical records are not rewritten.
- Test-first frontend work initially failed on formatting, URL restoration, historical event labels,
  clean-state language, bank-risk language and expired controls. The implementations were added
  until the focused tests passed.
- Limited persisted-data browser review exposed two additional AI-assisted implementation mistakes:
  a 20-pixel page overflow at a 653-pixel viewport and a raw known case UUID retained inside a
  proposal rationale. Grid children now shrink within the viewport, and known current case IDs are
  mapped to their `RO-xx` reference at presentation time without changing stored model text.
- Recorded the blank Swagger surface and its observed CSP
  (`default-src 'none'; frame-ancestors 'none'`) for Phase 5 without weakening the policy.
- Final verification: 19 frontend tests, TypeScript/Vite build, ESLint, Prettier, Ruff and four
  focused backend cancellation/persistence tests pass. Backend, frontend and PostgreSQL are healthy.
  No commit, push, deployment, AgentScope change or Prompt 7 work occurred.

## 12 December 2026 — Phase 4 Part 2, Prompt 7

- Audited every active frontend route against the FastAPI schemas and replaced open business-record
  types with invoice, purchase-order, receipt, payment, supplier and pagination contracts.
- AI-assisted state correction. The initial workspace hook allowed a slow response for case A to
  overwrite a later selection of case B. Added a monotonic selection generation and a regression
  that resolves A after B; B remains authoritative.
- AI-assisted action-safety correction. A lost decision response produced an error without learning
  whether the server committed it. Consequential mutations remain single-attempt, but failure now
  triggers read-only run/record/audit reconciliation. A deterministic test verifies one mutation
  call and recovery to the authoritative approved state.
- Financial correction. The dashboard summed every finding from every attempt, double counting
  retries and combining duplicate-payment risk with reconciliation exposure. It now sums only
  quantity/price components from the latest validated run per case. A database regression proves
  INR 60,800 + INR 25,200 = INR 86,000 while excluding an older INR 999 claim, INR 120,000 duplicate
  exposure and unquantified bank risk.
- Lifecycle correction. `ACTION_EXECUTED` cases were never counted as completed, and historical
  approved/rejected SSE streams were not terminal. Both semantics were aligned with the actual
  action workflow without changing proposal authorization.
- Responsive review at 1440, 1280, 768 and 390 pixels found no page overflow but exposed 38 × 40
  pixel mobile navigation targets. Raised interactive controls and verified each mobile navigation
  target at 44 × 44 pixels with no unnamed focusable control in the reviewed AX tree.
- Complete offline verification passed 134 backend tests and 28 frontend tests. TypeScript, ESLint,
  Prettier, Ruff and the production build pass. Ruff also mechanically reformatted nine earlier
  Phase 3 files; no logic changed. No live Gemini call or owner manual-QA automation occurred.

## 12 December 2026 — Phase 5, Prompt 8

- Audited session, identifier, MCP, prompt-injection, financial, approval, provider, publication
  and deployment boundaries. Existing server-owned scope and transaction controls were retained.
- AI-assisted reliability correction. Process shutdown previously classified an infrastructure
  interruption as a user cancellation. Shutdown-owned tasks now persist `INTERRUPTED` with
  `PROCESS_SHUTDOWN`; explicit user stops remain `CANCELLED_BY_USER`.
- Added PostgreSQL-coordinated session and investigation admission, request-body and SSE lifetime
  limits. Advisory transaction locks make the decisions shared across restarts/processes while the
  enforced one-worker rule preserves in-process task ownership.
- Added fail-closed production settings, allowlisted JSON request diagnostics and request IDs.
  Development Swagger receives a route-specific CSP; production interactive docs are disabled.
- Added a locked multi-stage Docker build. The local image built successfully. npm audit and
  pip-audit reported no known registry vulnerabilities; the repository-local JSON shim remains an
  explicitly source-reviewed audit exclusion.
- Complete offline verification passed 146 backend and 28 frontend tests, Ruff, TypeScript,
  ESLint, Prettier and the production build. Secret/publication scans found no candidate credential
  files or frontend bundle patterns. No live Gemini call, browser automation, database reset,
  deployment, commit, push, AgentScope action or owner manual test occurred.

## 12 December 2026 — Phase 6, Prompt 9 (authorization checkpoint)

- Revalidated the single Docker web-service/same-region PostgreSQL design against current Render
  documentation. The provisional free plan has cold starts, ephemeral web storage and a 30-day,
  no-backup database; no resource has been created.
- AI-assisted deployment correction. Render emits standard `postgresql://` connection strings,
  which would have selected an uninstalled SQLAlchemy driver. Configuration now normalizes both
  application and MCP URLs to Psycopg 3 and rejects a production MCP credential that is not the
  dedicated `resolveops_mcp` role on the same database.
- AI-assisted frontend correction. The Phase 5 API CSP also covered production static assets and
  would have blocked the React bundle. Frontend routes now receive a strict same-origin CSP while
  API routes retain `default-src 'none'`; focused regression tests pass.
- The sanitized publication audit found no Git history, remote or staged content. One secret-pattern
  result is the intentional placeholder in `.env.example`; two personal absolute workspace paths
  were removed. GitHub authentication is currently invalid and publication awaits owner approval.
- Prepared the cloud guide, production runbook, Phase 6 checkpoint report and exactly 30 owner-only
  manual tests. No live Gemini request, manual QA, commit, push, publication or cloud provisioning
  occurred.

## 12 December 2026 — Phase 6 production MCP privilege blocker

- Published commit `eaedc4d` and deployed the free Singapore Render service. Engineering smoke
  checks passed for frontend assets, health/readiness, authentication boundary, corrected CORS,
  security headers and the secure production session cookie without starting an investigation.
- AI-assisted security correction. The initial deployment plan incorrectly treated a second
  Render-managed rotation credential as an independent least-privilege role. Catalog diagnostics
  proved `session_user=resolveops_mcp` but `current_user=resolveops_admin`; direct administrator
  membership allowed both inheritance and `SET`, and a global role setting selected the
  administrator. The public service was suspended immediately. No business mutation or live Gemini
  request occurred during diagnosis.
- Prepared, but did not apply, the permanent correction: independently SQL-created
  `resolveops_mcp_runtime`, migration `9c42a6d1e8f0` to retarget grants and RLS, forbidden connection
  override validation, fail-closed startup/transaction privilege checks, explicit read-only MCP
  transactions, secure hidden-input bootstrap/diagnostic tools and deterministic security tests.
- Verification passed: 27 focused security/configuration tests, all 95 unit tests, Ruff, Python
  compilation, Alembic head inspection and offline SQL generation for the new revision. Production
  SQL was not executed and no secret value appeared in test output.
- Production SQL, credential configuration, commit, push, redeployment and service resumption remain
  owner-gated. The temporary external database `/32` remains only for the authorized correction
  workflow and must be removed immediately after final database verification.
- Owner-authorized production bootstrap created `resolveops_mcp_runtime`; read-only catalog checks
  confirmed LOGIN, NOINHERIT, no memberships, restricted flags and a read-only default. Authorized
  migration `9c42a6d1e8f0` then applied transactionally. Production verification passed authenticated
  and effective identity, exact SELECT scope, denied writes/schema creation, administrator
  isolation, actual read-only transactions, policy metadata, empty-scope denial and known-session
  RLS isolation. The public service remained suspended and no model call occurred.
- AI-assisted test-output mistake. The first sandboxed integration run could not reach the
  localhost-only PostgreSQL port, and its raw exception output included the local development
  database password. Subsequent test commands capture and sanitize failures before emitting them.
  The credential is local-only and the database port is bound to `127.0.0.1`; local credential
  rotation remains a separate owner decision before publication.
- Complete offline verification passed 176 backend tests and 28 frontend tests. Ruff, Python
  formatting, TypeScript, ESLint, Prettier and the production frontend build pass. Zero live Gemini
  calls, commits, pushes, redeployments or service resumptions occurred.

## 13 December 2026 — Phase 6 material-category contract correction

- AI-assisted reliability correction. Production investigation `6499a5de` completed its eight MCP
  calls but both constrained outputs used a material finding category unsupported by the active
  deterministic evidence. The compact context advertised inactive unquantified finding types, and
  sanitized repair feedback did not state the safe active-category allowlist.
- Finalization now derives one active material-category contract from mandatory deterministic
  evidence and gives the same contract to initial generation and the single bounded repair. Empty
  contracts explicitly prohibit material findings; null financial fields are instructed only for
  active unquantified requirements. Existing validators, financial rules, evidence checks, action
  authorization and all execution budgets remain authoritative and unchanged.
- Offline verification passed 196 backend tests and 28 frontend tests, all formatting, lint, type
  and production build checks, plus a production-equivalent Linux MCP boundary check against a
  disposable restricted PostgreSQL role. No live Gemini request, production retry, commit, push or
  deployment occurred; the failed investigation remains preserved as evidence.

## 13 December 2026 — Phase 6 lifecycle and metrics presentation corrections

- AI-assisted cancellation correction (F09). Completed provider and MCP work was already durable in
  ordered run events, but only normal agent finalization reconstructed it. Manager cancellation
  fallback and the API's no-active-process fallback marked runs terminal without reconciling the run
  metrics, leaving factual progress displayed as zero. One session-scoped, idempotent event
  reconstruction path now serves all three cancellation exits. It reports only completed known
  usage, keeps interrupted usage explicitly partial and assigns rather than increments totals.
- AI-assisted lifecycle correction (F10–F11). The frontend previously compared every proposal's
  historical deadline before considering its state and rendered raw investigation status in several
  views. That made executed proposals appear expired and allowed an expired pending proposal to
  remain "Awaiting approval" outside the Decision Center. A shared effective-lifecycle helper now
  expires only actionable pending or approved proposals when complete deadline metadata is present;
  executed, rejected and cancelled states retain terminal precedence across the heading, history,
  queue, overview and Decision Center. Backend authorization remains authoritative and unchanged.
- AI-assisted financial presentation correction (F12). A proposal's deterministic reconciliation
  total was labeled generically as "Verified exposure," which made a valid zero reconciliation total
  appear to contradict a separately validated duplicate-payment finding. The label now states
  "Verified reconciliation exposure," while duplicate-payment exposure is rendered separately from
  validated typed findings without aggregation. Existing unquantified bank-risk, missing-evidence,
  Decimal and authorization validation remains unchanged.
- The production document title is now "ResolveOps AI · Procurement Operations" (F13).
- Regression evidence: focused cancellation/API/runtime tests passed 14/14 and focused lifecycle UI
  tests passed 19/19. Complete offline verification passed 197 backend and 40 frontend tests, Ruff
  lint/format, ESLint, Prettier, TypeScript checking and the production frontend/Docker builds. The
  production-equivalent Linux image discovered restored local test-infrastructure drift (missing
  runtime role and revision `3ef75c6b8d48`); only `resolveops_test` was advanced to the existing
  security revision, after which the restricted MCP boundary passed with 11 tools and no primary
  application secrets in the subprocess. No live model call, production mutation, owner manual test,
  commit, push or deployment occurred.
- Unresolved security observation: the Browser B synthetic demo session associated with case
  `037adb7b-70ad-48cf-bb7a-58dac780238d`, investigation
  `3a95668c-baae-4c0a-b958-b6164dae93d5` and proposal
  `4f7440fc-2413-4589-9d68-68ee037fa196` had its signed session cookie disclosed during owner QA.
  No cookie value is recorded here. Targeted revocation has not been verified, the cookie must not be
  reused, and this journal does not claim that the session was revoked.

## 13 December 2026 — Phase 6 owner QA closeout

- Owner-operated production QA finished with 28/30 tests fully passed. Test 28 and Test 30 remain
  PARTIAL; they are not counted as passes and Phase 6 is not recorded as 30/30 complete.
- Test 28 production evidence verifies missing-CSRF rejection twice. Authenticated invalid-Origin
  rejection and unchanged pending-proposal/action-digest/invoice/audit state remain unverified.
  Firefox could not edit `Origin`; the first PowerShell 5.1 attempt misparsed `finally` at
  `locate_ro02`; the standalone PowerShell attempt ended there with sanitized
  `NETWORK_REQUEST_FAILED`; and the Python standard-library preflight timed out during fresh-session
  creation. Every failed helper attempt started zero investigations, so none consumed Gemini usage.
- Test 30 production evidence verifies service recovery, persistence of investigations and audit
  records, all eight cases and consistent financial totals across cancellation/deployment activity.
  The per-session eleventh-start HTTP 429 and persistence of that quota across deployment remain
  unverified.
- Automated evidence remains separate: 197 backend plus 40 frontend tests passed (237/237), and all
  F09–F13 production retests passed. Existing tests cover missing CSRF and adjacent 429 boundaries,
  but do not directly establish invalid-Origin proposal integrity or the hourly investigation quota
  surviving a production deployment.
- The disclosed Browser B session remains unrevoked. Targeted invalidation was blocked because
  secure production database access was unavailable after removal of the external allowlist; the
  database boundary was not weakened. The session cookie must not be reused, and historical records
  remain intact.
- AI-assisted manual-verification correction. Browser and two PowerShell approaches were unsuitable
  for the strict Origin check. A standard-library Python helper was prepared with in-memory cookies,
  sanitized output, a zero-investigation preflight and a one-investigation run mode, but its first
  production preflight timed out before session creation. It remains uncommitted and unproven in
  production; retain it for revision rather than publishing or treating it as test evidence.
- Phase 6 formal acceptance remains NO-GO on the two outstanding production boundaries. Phase 7
  Prompt 10 is conditionally ready for evidence/documentation work only if it carries these partial
  results and the security observation without claiming Phase 6 completion. No Prompt 10 work was
  started by this closeout.

## 13 December 2026 — Phase 7, Prompt 10

- Consolidated the eight synthetic procurement scenarios into versioned evaluation dataset
  `resolveops-procurement-v1`. Ground truth traces to seed records and deterministic reconciliation,
  not production prompts or hardcoded agent behavior.
- Added a zero-network offline evaluator using the production agent and validators with an in-memory
  mock provider/MCP boundary. Eight supported outputs passed and eight plausible unsupported outputs
  failed closed after the existing single repair. Explicit denominators distinguish contract
  precision/recall, financial semantics, evidence, action, authorization and safe rejection.
- AI-assisted evaluation correction. The first focused quality gate found one Ruff Yoda-condition
  violation and one formatting difference in the new evaluator test/code. Both were corrected before
  recording results; the initial test logic itself passed 10/10.
- Focused Prompt 10 verification passed 52/52 evaluator, material-category, material-coverage,
  typed-financial and finalization tests. Ruff lint and format checks passed. The previously completed
  237/237 full backend/frontend regression remains separate and was not unnecessarily rerun because
  production application code did not change.
- Separated deterministic, mock-provider, retained live-Gemini and owner production evidence. The
  four comparable live traces average 16,037.75 reported tokens and 7,885.75 ms model latency, but
  the incomplete attempt population does not support a live accuracy, repeatability or cost claim.
- Mapped R01–R18 and the security/reliability controls to actual evidence. Phase 6 remains 28 fully
  passed and 2 partial: authenticated invalid-Origin proposal integrity and hourly quota persistence
  across deployment are outstanding. The disclosed Browser B session remains unrevoked.
- No live Gemini call, production access/mutation, deployment, production application change,
  AgentScope action, owner manual test, commit or push occurred. Prompt 11 was not started.

## 14 December 2026 — Phase 7, Prompt 11

- Rewrote the README and onboarding path around the current deployed application, actual `/api/v1`
  routes, private MCP/runtime-role boundary, versioned evaluation and explicit Phase 6 limitations.
- Documentation-drift correction. The README still described deployment as pending; the system
  architecture used obsolete pre-versioned run/cancel/decision routes; streaming and approval docs
  used `/stop` and `/execute`; and the cloud guide still described the service as suspended before
  the hardened replacement. Current-state docs now match the implementation and deployment while
  historical phase reports remain unchanged.
- Added three accepted ADRs covering the platform/data stack, agent/evidence/security boundary and
  interaction/delivery/reliability/evaluation decisions. Alternatives are described as considered,
  not falsely benchmarked.
- Added a security and limitations register, AI assistance disclosure, concise documentation index
  and 50-question interview guide with 30-second, 90-second and five-minute explanations plus an
  exact RO-07 walkthrough.
- Preserved evidence boundaries: prior full regression 237/237; Prompt 10 focused selection 52/52;
  mock-provider evaluation 8 valid/8 safely rejected; owner production QA 28 fully passed/2 partial.
  The Browser B session remains unrevoked and the unsuccessful Test 28 helper remains uncommitted.
- No production source/configuration/database change, Gemini call, owner manual test, Docker rebuild,
  deployment, commit, push, AgentScope action or Prompt 12 work occurred.

## 14 December 2026 — Phase 8, Prompt 12 engineering audit

- Reconciled the published `main` branch, deployed commit, all phase reports, requirements,
  evaluation evidence, security register, README and journal. Local and remote HEAD matched
  `5a11bcb922f664cd328ca0eda06491782c944ce8`; the deployed-to-HEAD delta contains only the
  published 27 documentation/evaluation files.
- AI-assisted final-regression correction. The first complete backend run passed 200 tests and
  failed seven MCP tests because the restored ignored `.env` still selected legacy
  `resolveops_mcp`, while migration head had moved grants/RLS to `resolveops_mcp_runtime`. Running
  against the hardened role reduced this to two stale assertions: PostgreSQL denied writes with
  read-only SQLSTATE `25006`, but the tests accepted only permission-denied `42501`.
- Corrected only local onboarding/test scope: `.env.example` and the local guide now select the
  independent runtime role; integration setup routes both application and MCP access to
  `resolveops_test`; write-denial tests accept only `25006` or `42501`. Focused tests passed 2/2 and
  the final backend suite passed 207/207. No production application source, migration, dependency,
  Docker or deployed configuration changed.
- Frontend verification passed 40/40 plus TypeScript, ESLint, Prettier and the production build.
  Ruff lint/format covered 85 tracked Python files. npm reported zero vulnerabilities; the Python
  registry audit found none and retained the disclosed local-orjson exclusion.
- The offline evaluator reproduced the published eight-positive/eight-negative baseline exactly
  except for `generatedAt`, with zero network/provider calls. JSON parsing, Markdown relative links,
  Git whitespace and credential scans passed.
- Fresh anonymous production checks returned HTTP 200 for root, health and readiness with expected
  security headers and title. Read-only Render metadata confirmed the hardened exact commit, Free
  Singapore plan, auto-deploy off, original service suspended and PostgreSQL available. No session,
  investigation, production mutation, restart or deployment occurred.
- Natural expiry of the disclosed Browser B session could not be established: the code has a
  24-hour default, but no trustworthy creation/expiry timestamp or database/API proof was available.
  It remains unrevoked, must not be reused and is not claimed expired.
- Added the final engineering audit and exactly 30 owner-only tests, all NOT RUN. The efficient plan
  uses ten starts in one owner session for eight scenarios plus two cancellations, one separate
  in-memory Test 28 run and no automatic retries. Phase 6 Tests 28/30, the video and final submission
  remain incomplete. No commit, push, Gemini call, AgentScope action or owner manual test occurred.

## 14 December 2026 — F14 evidence presentation correction

- Production manual review found that validated finding counts were present while expanded RO-01
  and RO-02 references displayed only “Evidence.” Typed MCP references were correctly validated and
  persisted as snake-case JSON, but the public finding schema used untyped dictionaries, so nested
  API aliases were not applied. The frontend expected camel-case keys and fell back to the generic
  label while omitting field paths and record identifiers.
- Added a typed, extra-forbidding API evidence-reference response. Historical snake-case JSON now
  validates without a data migration and serializes as `recordType`, `recordId`, `fieldPath`,
  `caseEvidenceVersion` and nullable `policyVersion`. Missing required identifiers fail closed.
  Frontend references now have an explicit TypeScript contract and display readable record/field
  labels with shortened synthetic identifiers.
- Corrected the timeline’s intrinsic sizing with shrink-safe tracks and full-width detail content.
  Below 480 CSS pixels, semantic definition-list labels and values stack; long technical identifiers
  remain wrap-safe. Existing table scrolling, focus, navigation and reduced-motion rules were not
  changed.
- AI-assisted test correction. A first CSS regression attempted to import raw styles through Vitest,
  but that test environment returned an empty CSS module. Replaced it with a deterministic,
  read-only stylesheet contract test rather than weakening the assertion. The sandbox also could
  not reach the healthy local database port, so database tests ran through the approved local test
  boundary without changing container state or touching AgentScope.
- Focused API, component, responsive and approval/execution checks passed. Complete verification
  passed 212 backend tests and 41 frontend tests, Ruff lint/format, TypeScript, ESLint, Prettier and
  the 33-module production build. The offline evaluator matched the published 8-valid/8-negative
  baseline except for `generatedAt`, with zero network or provider calls.
- No evidence validator, persisted JSON, schema migration, authorization/RLS rule, proposal digest,
  agent/provider configuration or production state changed. No live investigation, Gemini call,
  commit, push, deployment or AgentScope action occurred.

## 14 December 2026 — F15 timeline width correction

- Production review at 390 × 844 CSS pixels showed that the F14 shrink-safe timeline rule still
  collapsed event content. The marker is absolutely positioned and therefore does not participate
  in grid placement; the sole in-flow `.timeline-content` child was auto-placed into the explicit
  zero-width first track while the flexible second track remained unused.
- Replaced the two-track declaration with one `minmax(0, 1fr)` track. No overflow or text-breaking
  workaround was added. The semantic `details`/`dl`/`dt`/`dd` structure, keyboard-focus rules,
  independent table scrolling and reduced-motion rules were unchanged.
- A temporary local Chrome DevTools harness rendered the real Timeline component and stylesheet,
  then was removed. At 390 CSS pixels, content width changed from 0 to 295.219 pixels and
  `run.queued` from a 5.813-pixel character column to a readable 58.063-pixel value. Document
  `scrollWidth` equalled `clientWidth` at 390, 768 and 1440 pixels. Technical rows used one column
  at 390 and two columns at 768/1440; reduced-motion computed to 0.01 ms.
- The focused stylesheet contract first failed against the zero-width track, then passed after the
  correction. Complete verification passed 212 backend tests and 41 frontend tests, Ruff
  lint/format, TypeScript, ESLint, Prettier and the 33-module production build. The deterministic
  offline evaluator matched the published result except for `generatedAt`, with zero provider
  calls.
- No Gemini call, live investigation, database change, migration, deployment, commit, push or
  AgentScope action occurred. Existing F14 and Phase 8 work was preserved.

## 14 December 2026 — Final Phase 8 engineering closeout

- Owner confirmed production deployment `dep-dcfuiorncjis73erp9dg` on exact commit
  `83c716aaf0a4c8a3eeb52453552286960fe8e701`, live from 6:35:41 PM IST. The original Render service
  remains suspended.
- Final owner acceptance is Phase 3 30/30, Phase 6 30/30 and Phase 8 30/30. Phase 6 Tests 28 and 30
  were closed through Phase 8: the isolated in-memory helper verified HTTP 403 `CSRF_REQUIRED` and
  HTTP 403 `ORIGIN_REJECTED` without changing proposal/digest/invoice/case/audit state, and the
  morning session verified the hourly rejection persisted across deployment.
- Phase 8 recorded 12 accepted investigation starts across isolated sessions, including RO-06
  active-cancellation attempt 4 (`9CCD5EAD`) at 6:39 PM IST. Denied quota requests are not counted
  as starts. After refresh the cancelled run retained one model call, two reported MCP requests,
  968 reported provider tokens, 1.3 seconds model latency, zero retries and ten events. Only one MCP
  completion was visibly confirmed, and the supplied UI did not explicitly label usage as partial.
- F14 production review displayed 11 evidence references across RO-01, RO-02, RO-04 and RO-05 with
  record types, field descriptions and shortened IDs; full UUID-level resolution relies on
  regression evidence. F15 production mobile review confirmed readable timeline content after local
  Chrome checks at 1440, 768 and 390 CSS pixels. Prior keyboard, dialog, focus, reduced-motion,
  navigation and touch-target checks are targeted evidence, not accessibility certification.
- RO-03 expiry remained consistent across workspace, history, Decision Center and queue while the
  INR 1,000 discrepancy remained intact. Foreign case/investigation access returned HTTP 404;
  unauthenticated mutation returned HTTP 401 `AUTHENTICATION_REQUIRED`; financial/history/action
  records survived redeployment.
- Final automated regression remains separately 212/212 backend and 41/41 frontend (253/253).
  Eight live procurement scenarios were accepted. The deterministic offline evaluator separately
  passed 8/8 valid and safely rejected 8/8 invalid mock-provider cases. These populations are not
  combined into an accuracy statistic.
- The disclosed Browser B session remains unrevoked and its natural expiry was not independently
  verified. Its cookie is not reproduced and must not be reused. Free-tier cold starts, provider
  variability, synthetic-only data and the database expiration lifecycle remain documented.
- Reconciled the final audit, requirements, README, evaluation/security/reliability documents and
  all three owner QA checklists. `scripts/manual_test_28.py` remains untracked and excluded. No live
  investigation, Gemini call, production mutation, new deployment, commit, push or AgentScope
  action occurred during documentation closeout.
