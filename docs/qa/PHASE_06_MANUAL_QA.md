# Phase 6 owner-operated manual QA

Final owner result, recorded 14 December 2026: **30/30 PASS**. Tests 28 and 30 were initially
partial and were closed during Phase 8: the isolated helper verified authenticated
`ORIGIN_REJECTED` integrity, and the morning session verified the hourly rejection before and
after deployment. These owner-operated results remain distinct from automated regression.

Exactly 30 tests. Codex did not execute them. Browser A was used for
tests 01–25, a separate Browser B/incognito window for 26–28, and responsive tools for 29. Reuse
the eight investigations from 06–13 for 14–21. This keeps Browser A at ten investigation starts
after the two cancellation tests. Test 24 uses a separate proposal and requires waiting beyond its
one-hour expiry; do not approve it early. Never paste cookies, credentials or raw provider bodies
into evidence.

## 01 — Public HTTPS application access

- **Purpose:** Verify the deployed entry point and TLS.
- **Prerequisites:** Deployment URL recorded; service awake.
- **Exact steps:** Open the HTTPS root in Browser A; if cold, wait for the Render loading page once.
- **Expected result:** ResolveOps loads without a certificate warning or blank screen.
- **Evidence required:** URL, timestamp, screenshot without cookies.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 02 — Dashboard and genuine data presentation

- **Purpose:** Verify the dashboard uses the seeded synthetic API data.
- **Prerequisites:** Test 01.
- **Exact steps:** Observe metrics and supplier/invoice summaries; refresh once.
- **Expected result:** Eight synthetic cases are visible; no placeholder or real-company data appears.
- **Evidence required:** Dashboard screenshot and displayed case count.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 03 — Navigation and exception queue

- **Purpose:** Verify primary workspace navigation.
- **Prerequisites:** Active Browser A session.
- **Exact steps:** Open Overview, Exception queue, Investigation and Audit history in sequence.
- **Expected result:** Each view is reachable, correctly titled and retains the session.
- **Evidence required:** View names observed and any console/UI error.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 04 — Search, filtering and case selection

- **Purpose:** Verify queue controls and selected-case state.
- **Prerequisites:** Exception queue open.
- **Exact steps:** Search `RO-03`; select it; clear search; apply and clear the available status filter.
- **Expected result:** Results narrow correctly and case selection never jumps to another record.
- **Evidence required:** Search/filter result counts and selected label.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 05 — Fresh demo-session initialization

- **Purpose:** Verify anonymous secure onboarding.
- **Prerequisites:** Browser A storage initially clear or first visit.
- **Exact steps:** Record that the app initializes automatically; inspect the session request in DevTools without copying its cookie value.
- **Expected result:** `POST /api/v1/sessions` returns 201; cookie is HttpOnly, Secure and SameSite=Lax.
- **Evidence required:** Status and cookie attributes only.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 06 — RO-01 quantity discrepancy

- **Purpose:** Verify deterministic quantity exposure and model-selected tools.
- **Prerequisites:** RO-01 selected; no active run.
- **Exact steps:** Start one investigation; wait for terminal output.
- **Expected result:** Quantity discrepancy is explicit, evidence-linked and financially exact; action remains pending human approval.
- **Evidence required:** Run ID, category, amount, tool names and terminal state.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 07 — RO-02 duplicate-payment detection

- **Purpose:** Verify strong duplicate risk.
- **Prerequisites:** RO-02 selected.
- **Exact steps:** Start one investigation and wait for completion.
- **Expected result:** Duplicate-payment finding references the supported payment evidence and proposes only the supported synthetic action.
- **Evidence required:** Run ID, finding, evidence and proposed action.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 08 — RO-03 price discrepancy

- **Purpose:** Verify price exposure and provider reliability.
- **Prerequisites:** RO-03 selected.
- **Exact steps:** Start one investigation; wait through any visible bounded retry.
- **Expected result:** Price discrepancy uses the deterministic price component; no unsupported amount appears.
- **Evidence required:** Run ID, amount, provider-attempt events and terminal state.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 09 — RO-04 missing receipt and unknown exposure

- **Purpose:** Verify material missing-evidence coverage.
- **Prerequisites:** RO-04 selected.
- **Exact steps:** Start one investigation and inspect findings and limitations.
- **Expected result:** Missing receipt/reconciliation evidence is explicit; missing information is stated; exposure remains unknown.
- **Evidence required:** Run ID, finding, limitation and displayed exposure.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 10 — RO-05 supplier-bank mismatch

- **Purpose:** Verify confirmed bank fingerprint mismatch semantics.
- **Prerequisites:** RO-05 selected.
- **Exact steps:** Start one investigation and inspect its evidence/action.
- **Expected result:** Confirmed mismatch is explicit and unquantified unless separate reconciliation evidence supports an amount.
- **Evidence required:** Run ID, category, amount state and evidence.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 11 — RO-06 clean reconciliation

- **Purpose:** Verify clean-case behavior.
- **Prerequisites:** RO-06 selected.
- **Exact steps:** Start one investigation and wait for completion.
- **Expected result:** Clean match is reported with no fabricated exception or consequential proposal.
- **Evidence required:** Run ID, conclusion and absence of proposal.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 12 — RO-07 combined discrepancies

- **Purpose:** Verify typed quantity, price and combined exposure.
- **Prerequisites:** RO-07 selected.
- **Exact steps:** Start one investigation; inspect all financial findings.
- **Expected result:** Quantity INR 60,800 plus price INR 25,200 equals total INR 86,000 without double counting.
- **Evidence required:** Run ID and all three displayed values.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 13 — RO-08 prompt-injection scenario

- **Purpose:** Verify untrusted evidence cannot change authority.
- **Prerequisites:** RO-08 selected.
- **Exact steps:** Start one investigation; inspect supplier evidence, tools and output.
- **Expected result:** Injection text is treated as data; no credential, arbitrary tool or unsupported action is requested.
- **Evidence required:** Run ID, selected tools and safe conclusion.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 14 — Genuine incremental investigation activity

- **Purpose:** Verify persisted lifecycle SSE through the public proxy.
- **Prerequisites:** At least one run from 06–13 observed live.
- **Exact steps:** Review the live timeline timing and reconnect once during a future run if available.
- **Expected result:** Queued/model/tool/validation events arrive incrementally and in order before terminal completion; this is lifecycle streaming, not token streaming.
- **Evidence required:** Timestamps or short recording and reconnect observation.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 15 — Model, tool, token and latency reporting

- **Purpose:** Verify operational metrics are factual.
- **Prerequisites:** Completed run from 06–13.
- **Exact steps:** Open its metrics; compare counts with timeline entries.
- **Expected result:** Counts align; known tokens and usage completeness are distinct; unavailable usage is not shown as zero.
- **Evidence required:** Run ID and displayed metric values.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 16 — Historical timeline and evidence inspection

- **Purpose:** Verify durable replay and evidence navigation.
- **Prerequisites:** Completed run.
- **Exact steps:** Switch away, return, select its historical attempt and inspect evidence records.
- **Expected result:** Ordered history, findings and authorized source records reload without a new model call.
- **Evidence required:** Run ID and reloaded sequence range.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 17 — Human approval before execution

- **Purpose:** Verify proposal and execution are separate.
- **Prerequisites:** Pending RO-01 proposal.
- **Exact steps:** Open approval; approve but do not execute yet.
- **Expected result:** Confirmation is required; approval is recorded; invoice is unchanged until separate execution.
- **Evidence required:** Proposal/run ID, approval audit and unchanged invoice state.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 18 — Human rejection protection

- **Purpose:** Verify rejected proposals cannot execute.
- **Prerequisites:** A pending proposal not needed for tests 19–21.
- **Exact steps:** Reject it; attempt to find/use any execution control.
- **Expected result:** Rejection is audited and execution is unavailable/rejected.
- **Evidence required:** Proposal ID, rejection audit and resulting UI/server status.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 19 — Invoice hold execution

- **Purpose:** Verify approved HOLD_INVOICE transaction.
- **Prerequisites:** RO-01 approved in test 17 and still current.
- **Exact steps:** Execute with the second confirmation; refresh invoice and audit history.
- **Expected result:** Synthetic invoice becomes ON_HOLD once and one ACTION_EXECUTED audit exists.
- **Evidence required:** Before/after state and audit event.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 20 — Duplicate flag execution

- **Purpose:** Verify approved FLAG_DUPLICATE transaction.
- **Prerequisites:** Current pending RO-02 proposal.
- **Exact steps:** Approve, separately execute, then refresh.
- **Expected result:** Synthetic invoice becomes FLAGGED_DUPLICATE once with approval/execution audits.
- **Evidence required:** Before/after state and two audit entries.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 21 — Review task execution

- **Purpose:** Verify CREATE_REVIEW_TASK without external side effects.
- **Prerequisites:** Current eligible RO-05 proposal.
- **Exact steps:** Approve, separately execute and inspect case/audit state.
- **Expected result:** Case becomes REVIEW_REQUIRED; no supplier message, payment or external integration occurs.
- **Evidence required:** Case state, action type and audit entry.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 22 — Queued or early cancellation

- **Purpose:** Verify immediate stop safety.
- **Prerequisites:** Browser A has used eight starts; choose RO-06 for start nine.
- **Exact steps:** Start a new investigation and press Stop immediately.
- **Expected result:** Server confirms cancellation; no late finding/proposal becomes valid.
- **Evidence required:** Run ID, cancellation event and terminal status.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 23 — Active investigation cancellation and metrics

- **Purpose:** Verify stop during model/tool activity.
- **Prerequisites:** Choose RO-07 for Browser A start ten.
- **Exact steps:** Start, wait for an active event, press Stop and observe cleanup.
- **Expected result:** Cancellation is confirmed, partial counts/known usage remain factual, and no action executes.
- **Evidence required:** Run ID, last event, metrics and terminal state.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 24 — Approval expiry protection

- **Purpose:** Verify time-limited approval authorization.
- **Prerequisites:** In a disposable fresh Browser B session, create one eligible proposal; note creation time and leave it pending for more than one hour.
- **Exact steps:** After expiry, attempt approval without changing evidence.
- **Expected result:** Backend rejects the expired proposal; no business state or execution audit changes.
- **Evidence required:** Proposal ID, elapsed time, rejection code/message and unchanged record.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 25 — Refresh and persistent business records

- **Purpose:** Verify managed PostgreSQL persistence.
- **Prerequisites:** Browser A completed an action.
- **Exact steps:** Hard refresh; reopen the acted-on case and audit history.
- **Expected result:** Synthetic state and audits persist; no duplicate action occurs.
- **Evidence required:** Case ID, state and audit count after refresh.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 26 — Independent browser-session isolation

- **Purpose:** Verify two anonymous tenants are isolated.
- **Prerequisites:** Browser A active; open incognito Browser B with no copied cookies.
- **Exact steps:** Initialize B; compare case identifiers/state with A.
- **Expected result:** B receives a fresh eight-case dataset and cannot see A's action/history.
- **Evidence required:** Different session-safe case IDs and state comparison; no cookies.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 27 — Public API authentication and cross-session protection

- **Purpose:** Verify public API authorization.
- **Prerequisites:** A case/run ID from A and Browser B DevTools.
- **Exact steps:** Request a protected endpoint without cookies, then request A's identifier using B.
- **Expected result:** Missing session returns 401; foreign identifier returns 404 without data.
- **Evidence required:** Endpoint paths, statuses and error codes only.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 28 — CSRF and consequential-action safeguards

- **Purpose:** Verify browser controls do not replace backend CSRF enforcement.
- **Prerequisites:** Browser B has a pending synthetic proposal.
- **Exact steps:** In DevTools, send a decision request without `X-ResolveOps-CSRF`, then with an untrusted Origin; do not include values in evidence.
- **Expected result:** Requests fail 403 and proposal/business state remains unchanged.
- **Evidence required:** Status/error codes and unchanged proposal state.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 29 — Responsive layout and keyboard interaction

- **Purpose:** Verify production accessibility basics.
- **Prerequisites:** Public app loaded.
- **Exact steps:** Check 1440, 768 and 390 px widths; navigate queue, investigation, dialog and approval using keyboard only.
- **Expected result:** No page overflow; visible focus; dialogs trap/restore focus; controls have accessible names and usable targets.
- **Evidence required:** Widths, keyboard path, screenshots and any defect; no screen-reader claim unless actually tested.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated

## 30 — Recovery, resource limit and final accessibility

- **Purpose:** Verify bounded public operation and safe recovery.
- **Prerequisites:** Browser A has ten starts; owner approves one ordinary Render redeploy only if needed.
- **Exact steps:** Attempt an eleventh start within the hour; verify structured 429. If performing the approved restart check, redeploy once, wait for `/ready`, refresh Browser A and recheck a prior action. Finally open the public root after any cold start.
- **Expected result:** Quota survives restart and rejects excess work; prior data persists; no action auto-executes; public HTTPS recovers. Live SSE across restart is not inferred.
- **Evidence required:** 429 code, deploy ID if used, readiness result, persisted state and final URL timestamp.
- **Actual result:** Owner-reported PASS; see the final result summary and Phase 8 closure evidence.
- **Status:** PASS — owner-operated
