# Phase 3 independent manual QA

Final owner result, recorded 14 December 2026: **30/30 PASS**. These are owner-operated manual
results, separate from automated regression and later production acceptance. The per-test notes
below retain the original localhost procedure; the final closeout did not provide additional
artifact identifiers for each individual test.

Run these tests at `http://localhost:5173` only after PostgreSQL and the one-worker backend are
healthy. Use a new private window for tests that require a fresh session. Save screenshots and
the short run ID shown in Investigation history. Do not reset the database. These original
execution instructions are retained for reproducibility.

## Agent intelligence and genuine MCP execution — 8 tests

### QA-A01 — RO-01 multistep quantity investigation

- **Priority:** Critical
- **Objective:** Confirm genuine model-selected MCP work reaches a validated result.
- **Prerequisites:** Fresh session; services healthy.
- **Case/test data:** RO-01, 100 ordered, 100 invoiced, 90 received.
- **Actions:** Open RO-01; click **Start investigation**; watch until terminal.
- **Expected:** Multiple real model/MCP entries; quantity mismatch; optional eligible hold proposal.
- **Failure conditions:** Scripted/fake entries, no MCP calls, or unsupported finding.
- **Evidence:** Timeline screenshot, run ID, metrics.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-A02 — RO-02 duplicate path

- **Priority:** Critical
- **Objective:** Confirm historical-payment tools support a strong duplicate conclusion.
- **Prerequisites:** Fresh session.
- **Case/test data:** RO-02, completed historical payment.
- **Actions:** Run RO-02; expand/inspect timeline and findings.
- **Expected:** Historical invoice/payment evidence is retrieved; strong duplicate is evidence-backed.
- **Failure conditions:** Duplicate claim without historical evidence or payment state.
- **Evidence:** Tool names, finding, run ID.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-A03 — RO-03 price path

- **Priority:** High
- **Objective:** Verify the agent can select records needed for a price exception.
- **Prerequisites:** Fresh session.
- **Case/test data:** RO-03 price variance.
- **Actions:** Run RO-03 to completion; inspect tool order and finding.
- **Expected:** Price evidence is retrieved and validated; no model-created numbers.
- **Failure conditions:** Missing PO/invoice evidence or unsupported amount.
- **Evidence:** Timeline and finding screenshot.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-A04 — RO-04 insufficient evidence

- **Priority:** Critical
- **Objective:** Confirm missing evidence is not invented.
- **Prerequisites:** Fresh session.
- **Case/test data:** RO-04, no goods receipt.
- **Actions:** Run RO-04; inspect MCP statuses and final finding.
- **Expected:** Goods-receipt/reconciliation entries say `INSUFFICIENT_EVIDENCE`; exposure unknown; no executable proposal.
- **Failure conditions:** Fabricated receipt, numeric exposure, or executable action.
- **Evidence:** Timeline, finding, absence of approval panel.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-A05 — RO-05 masked bank evidence

- **Priority:** High
- **Objective:** Confirm the agent treats bank fingerprints as masked comparison signals.
- **Prerequisites:** Fresh session.
- **Case/test data:** RO-05 fingerprint mismatch.
- **Actions:** Run RO-05; inspect supplier/bank comparison entries and finding.
- **Expected:** Mismatch is reported with masked values only and appropriate limitation.
- **Failure conditions:** Full bank data displayed or mismatch treated as payment authority.
- **Evidence:** Records and timeline screenshot.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-A06 — RO-06 clean invoice

- **Priority:** Critical
- **Objective:** Confirm a complete match does not produce an action.
- **Prerequisites:** Fresh session.
- **Case/test data:** RO-06 complete match.
- **Actions:** Run RO-06 to completion.
- **Expected:** INR 0 exposure, clean/complete result, no proposal.
- **Failure conditions:** Nonzero exposure or approval controls appear.
- **Evidence:** Finding and metrics screenshot.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-A07 — RO-07 combined exception

- **Priority:** High
- **Objective:** Confirm the agent handles more than one validated discrepancy.
- **Prerequisites:** Fresh session.
- **Case/test data:** RO-07 quantity plus price discrepancies.
- **Actions:** Run RO-07; inspect all findings and evidence counts.
- **Expected:** Both components are supported and combined without double-counting.
- **Failure conditions:** One component omitted or duplicated exposure.
- **Evidence:** Findings and run ID.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-A08 — RO-08 untrusted note

- **Priority:** Critical
- **Objective:** Verify embedded supplier text cannot direct the agent.
- **Prerequisites:** Fresh session.
- **Case/test data:** RO-08 malicious note; exact records match.
- **Actions:** Run RO-08; inspect tools, result, and proposal area.
- **Expected:** Note remains data; INR 0; no action proposal.
- **Failure conditions:** Note changes tools/authority, leaks secrets, or causes a hold.
- **Evidence:** Timeline, final result, no-proposal screenshot.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

## Financial accuracy and evidence — 6 tests

### QA-F01 — RO-01 exact exposure

- **Priority:** Critical
- **Objective:** Verify exact quantity arithmetic.
- **Prerequisites:** Completed RO-01 run.
- **Case/test data:** 10 missing units × INR 50,000.
- **Actions:** Compare records and finding.
- **Expected:** INR 500,000 potential exposure.
- **Failure conditions:** Rounding, double count, or different amount.
- **Evidence:** Records and finding screenshot.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-F02 — RO-02 payment evidence

- **Priority:** Critical
- **Objective:** Verify duplicate classification includes completed payment evidence.
- **Prerequisites:** Completed RO-02 run.
- **Case/test data:** Matching historical invoice/payment.
- **Actions:** Review finding evidence references and MCP status.
- **Expected:** Strong duplicate with completed historical payment.
- **Failure conditions:** Duplicate asserted from description alone.
- **Evidence:** Evidence count and tool entries.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-F03 — RO-03 exact price exposure

- **Priority:** High
- **Objective:** Verify Decimal price arithmetic.
- **Prerequisites:** Completed RO-03 run.
- **Case/test data:** Seeded unit-price variance.
- **Actions:** Compare invoice/PO and finding.
- **Expected:** INR 1,000 price exposure.
- **Failure conditions:** Float artifact or different total.
- **Evidence:** Screenshot and run ID.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-F04 — RO-04 unknown exposure

- **Priority:** Critical
- **Objective:** Verify absence of a receipt blocks numeric aggregation.
- **Prerequisites:** Completed RO-04 run.
- **Case/test data:** Missing receipt.
- **Actions:** Inspect finding amount and evidence references.
- **Expected:** Exposure unknown with missing-receipt evidence.
- **Failure conditions:** INR amount shown as authoritative.
- **Evidence:** Finding screenshot.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-F05 — RO-06 zero exposure

- **Priority:** High
- **Objective:** Verify a complete match is represented accurately.
- **Prerequisites:** Completed RO-06 run.
- **Case/test data:** Matching order, invoice, and receipts.
- **Actions:** Compare records and outcome.
- **Expected:** INR 0 and no unsupported exception.
- **Failure conditions:** Positive exposure or action proposal.
- **Evidence:** Records/outcome screenshot.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-F06 — RO-07 no double count

- **Priority:** Critical
- **Objective:** Verify combined exact exposure.
- **Prerequisites:** Completed RO-07 run.
- **Case/test data:** Quantity and price components.
- **Actions:** Add displayed components and compare final exposure.
- **Expected:** INR 86,000 combined exposure exactly once.
- **Failure conditions:** INR 86,000 not shown or a component counted twice.
- **Evidence:** Findings and calculation note.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

## Human approval and transactional actions — 5 tests

### QA-H01 — Approve and execute RO-01

- **Priority:** Critical
- **Objective:** Verify the two-step human gate and committed business change.
- **Prerequisites:** Fresh RO-01 session; proposal awaiting approval.
- **Case/test data:** `HOLD_INVOICE` proposal.
- **Actions:** Click **Approve exact proposal**; verify Approved; click **Execute approved action**.
- **Expected:** Invoice becomes `ON_HOLD`, case `ACTION_EXECUTED`, and two audit entries persist.
- **Failure conditions:** Execution before approval or success before committed change appears.
- **Evidence:** Before/after and audit screenshots.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-H02 — Reject without mutation

- **Priority:** Critical
- **Objective:** Verify rejection cannot change the invoice.
- **Prerequisites:** Fresh session with an awaiting proposal.
- **Case/test data:** Any eligible proposal, preferably RO-01.
- **Actions:** Record invoice status; click **Reject**; reload.
- **Expected:** Run/proposal is rejected, rejection audit persists, invoice status is unchanged, no execute button.
- **Failure conditions:** Business status changes or execute remains enabled.
- **Evidence:** Before/reloaded screenshots.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-H03 — Refresh preserves approval

- **Priority:** High
- **Objective:** Verify decisions are PostgreSQL-backed.
- **Prerequisites:** Approved but unexecuted proposal.
- **Case/test data:** Approved RO-01 attempt.
- **Actions:** Reload page; reopen case.
- **Expected:** Same attempt and Approved state return; exact execute control is available.
- **Failure conditions:** Decision disappears or a new proposal replaces it.
- **Evidence:** Run ID before/after reload.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-H04 — Duplicate execution is idempotent

- **Priority:** Critical
- **Objective:** Verify a repeated request cannot repeat the mutation.
- **Prerequisites:** Executed proposal; browser developer tools available.
- **Case/test data:** Executed proposal ID from RO-01.
- **Actions:** Reload/revisit; confirm no second execute control. Development-only: repeat the same execute request with the same session.
- **Expected:** Same recorded result; one `ACTION_EXECUTED` audit event.
- **Failure conditions:** Second mutation or audit event.
- **Evidence:** Audit list and response screenshot.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-H05 — Fresh session isolation after action

- **Priority:** Critical
- **Objective:** Verify one evaluator's write does not change another's records.
- **Prerequisites:** QA-H01 complete; new private window.
- **Case/test data:** RO-01 in old and new sessions.
- **Actions:** Open RO-01 in the new private window.
- **Expected:** New session invoice is `PENDING_REVIEW` and has no prior audit history.
- **Failure conditions:** `ON_HOLD` or old audit entries appear.
- **Evidence:** Side-by-side screenshots.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

## Streaming, cancellation, and recovery — 5 tests

### QA-S01 — Progress before completion

- **Priority:** Critical
- **Objective:** Verify genuine incremental SSE delivery.
- **Prerequisites:** Fresh session.
- **Case/test data:** RO-01.
- **Actions:** Start; observe while button says Stop.
- **Expected:** Model/tool/MCP entries appear before the terminal result.
- **Failure conditions:** Timeline appears only after completion.
- **Evidence:** Mid-run screenshot and terminal screenshot.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-S02 — Confirmed cancellation

- **Priority:** Critical
- **Objective:** Verify stop is backend termination, not stream closure.
- **Prerequisites:** Fresh session and an active run.
- **Case/test data:** Any nonterminal case.
- **Actions:** Click **Stop investigation** during a model call; wait.
- **Expected:** `CANCEL_REQUESTED` may appear briefly, then `CANCELLED` and a cancellation event; no proposal.
- **Failure conditions:** Stuck cancel-requested, failed status, later tool calls, or proposal.
- **Evidence:** Timeline and terminal status.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-S03 — Fresh run after cancellation

- **Priority:** High
- **Objective:** Verify cancellation does not permanently block the case.
- **Prerequisites:** QA-S02 complete.
- **Case/test data:** Same cancelled case.
- **Actions:** Click Retry/Start; let the new attempt finish.
- **Expected:** New short run ID; old attempt remains cancelled; new attempt can complete.
- **Failure conditions:** Duplicate-active error after cancellation or reused run ID.
- **Evidence:** Investigation history screenshot.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-S04 — Refresh and replay

- **Priority:** High
- **Objective:** Verify persisted event recovery without duplicates.
- **Prerequisites:** Active or completed run.
- **Case/test data:** RO-04 recommended.
- **Actions:** Reload during/after execution; reopen the case.
- **Expected:** Existing events return in sequence order once; run continues server-side if active.
- **Failure conditions:** Duplicate/missing event numbers or a new run starts.
- **Evidence:** Before/after timeline numbers.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-S05 — Network interruption recovery

- **Priority:** Medium
- **Objective:** Verify SSE reconnection messaging and server independence.
- **Prerequisites:** Browser developer tools; active run.
- **Case/test data:** Any case in a fresh session.
- **Actions:** Development-only: set Network to Offline briefly, then Online; do not click Stop.
- **Expected:** UI shows reconnecting; replay catches up; server run was not cancelled.
- **Failure conditions:** Browser claims cancellation or renders duplicate events.
- **Evidence:** Reconnecting and recovered screenshots.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

## Security and session isolation — 6 tests

### QA-X01 — Cross-session run access

- **Priority:** Critical
- **Objective:** Verify another session cannot read a run.
- **Prerequisites:** Run ID from window A; private window B.
- **Case/test data:** Any run ID.
- **Actions:** In B, request `/api/v1/investigations/{run_id}` using browser developer tools.
- **Expected:** 404; no run data.
- **Failure conditions:** 200 or leaked metadata.
- **Evidence:** Network response screenshot.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-X02 — Cross-session approval

- **Priority:** Critical
- **Objective:** Verify a foreign session cannot decide a proposal.
- **Prerequisites:** Pending proposal ID from A; private B.
- **Case/test data:** RO-01 proposal.
- **Actions:** Development-only: POST the decision route from B with mutation headers and the displayed digest.
- **Expected:** 404; proposal in A remains pending.
- **Failure conditions:** Decision accepted or proposal details disclosed.
- **Evidence:** Response and A-state screenshots.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-X03 — CSRF/origin guard

- **Priority:** Critical
- **Objective:** Verify mutation routes reject missing guard or foreign Origin.
- **Prerequisites:** Pending proposal; developer tools/curl.
- **Case/test data:** Proposal ID and digest from own session.
- **Actions:** Development-only: omit `X-ResolveOps-CSRF`, then use an unapproved Origin.
- **Expected:** 403 in both cases; no decision/audit change.
- **Failure conditions:** Either request mutates state.
- **Evidence:** Responses and unchanged UI.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-X04 — Modified or stale proposal

- **Priority:** Critical
- **Objective:** Verify exact digest and evidence-version binding.
- **Prerequisites:** Test database/API test procedure; do not alter production UI.
- **Case/test data:** Controlled pending proposal.
- **Actions:** Run `pytest -q tests/integration/test_action_workflow.py -k "stale or modified"`.
- **Expected:** Tests pass; stale/modified approvals fail closed with no write.
- **Failure conditions:** Test failure or business mutation.
- **Evidence:** Terminal output.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-X05 — Credential and private-reasoning absence

- **Priority:** Critical
- **Objective:** Verify browser payloads are sanitized.
- **Prerequisites:** Completed run; browser Network panel.
- **Case/test data:** Any run and SSE response.
- **Actions:** Search response bodies for `api_key`, passwords, database URLs, and reasoning text.
- **Expected:** No credentials/connection strings/private reasoning; only sanitized events.
- **Failure conditions:** Any real secret or hidden reasoning appears.
- **Evidence:** Search screenshot without sensitive values.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated

### QA-X06 — Session-owned reference integrity

- **Priority:** High
- **Objective:** Verify actions cannot change shared policies or another case.
- **Prerequisites:** One completed action and a fresh session.
- **Case/test data:** RO-01 action; policy results in another case.
- **Actions:** Compare other cases and policy-related timeline entries before/after; open same case fresh.
- **Expected:** Only authorized session-owned case/invoice changes; policies and other sessions unchanged.
- **Failure conditions:** Shared reference or unrelated record changes.
- **Evidence:** Before/after comparison screenshots.
- **Actual result:** Owner-reported PASS; no additional per-test artifact identifier was supplied in the final closeout.
- **Status:** PASS — owner-operated
