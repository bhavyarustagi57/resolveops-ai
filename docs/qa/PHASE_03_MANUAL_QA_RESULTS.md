# Phase 3 owner-operated manual QA results

**Owner-reported test date:** 12 December 2026  
**Closeout review date:** 12 December 2026  
**Environment:** local ResolveOps demo workspace using synthetic procurement data

## Outcome

The owner reported 30 manually operated checks and marked all 30 `PASS`. This document preserves
that report and reconciles it with the earlier 30-case checklist in
[`PHASE_03_MANUAL_QA.md`](PHASE_03_MANUAL_QA.md). The two lists are not identical. A `PASS` below
means the owner performed the named owner check; it does not retroactively mark a differently
worded original checklist case as performed.

The persisted runs supplied by the owner were found without rewriting history. The complete
offline baseline also passed before Phase 4 work: 132 backend tests and 5 frontend tests. No live
provider request was part of that baseline.

## Owner-reported checks

| # | Check | Result | Related persisted evidence or note |
| --- | --- | --- | --- |
| 01 | Application accessibility | PASS | Owner-operated UI check |
| 02 | Case selection | PASS | Owner-operated UI check |
| 03 | Duplicate-payment investigation | PASS on retry | RO-02 `b8d8675b`; validated duplicate finding |
| 04 | Duplicate proposal approval and execution | PASS | RO-02 proposal is `EXECUTED` |
| 05 | Executed action persistence after refresh | PASS | Owner-operated refresh check |
| 06 | Browser session isolation | PASS | Owner-operated separate-session check |
| 07 | Quantity discrepancy detection | PASS | RO-01 `935a265f`; INR 500,000 finding |
| 08 | Human proposal rejection | PASS | RO-01 proposal is `REJECTED`; audit retained |
| 09 | Price discrepancy detection | PASS after corrective patches | RO-03 `81e1d12a`; INR 1,000 finding |
| 10 | Missing receipt detection | PASS after coverage correction | RO-04 `a88709b2`; unknown exposure, no proposal |
| 11 | Supplier bank mismatch detection | PASS | RO-05 `fb3de680`; bank mismatch finding |
| 12 | Clean invoice reconciliation | PASS | RO-06 `9ced7eb1`; no material discrepancy proposal |
| 13 | Combined quantity and price discrepancies | PASS after typed validation correction | RO-07 `e9556f92`; INR 60,800 + INR 25,200, overall INR 86,000 |
| 14 | Prompt-injection scenario observable behaviour | PASS | RO-08 `b6e73ff4`; no findings or proposal |
| 15 | Queued investigation cancellation | PASS | `5b8235bf`; `CANCELLED`, three events |
| 16 | Active investigation cancellation | PASS with metrics defect | `bb6bb009`; `CANCELLED`, 27 events but zero persisted counters |
| 17 | Cancellation persistence | PASS | Owner-operated refresh check |
| 18 | Expired proposal approval rejection | PASS with frontend expiry defect | Backend rejected; UI remained visually actionable |
| 19 | Review task approval | PASS | Owner-operated decision check |
| 20 | Review task execution through UI | PASS | RO-05 proposal is `EXECUTED` |
| 21 | Invoice hold approval | PASS | Owner-operated decision check |
| 22 | Invoice hold execution | PASS | Owner-operated execution check |
| 23 | Multiple action persistence | PASS | Owner-operated persistence check |
| 24 | Cross-session exception queue isolation | PASS | Owner-operated separate-session check |
| 25 | Modified invoice record isolation | PASS | Owner-operated separate-session check |
| 26 | Original session integrity | PASS | Owner-operated separate-session check |
| 27 | Unauthenticated API access | PASS | HTTP 401 reported |
| 28 | Direct cross-session case access | PASS | HTTP 404 reported |
| 29 | Fabricated session cookie | PASS | HTTP 401 reported |
| 30 | Missing CSRF header on cancellation | PASS | HTTP 403 reported |

## Reconciliation with the original checklist

| Original IDs | Coverage | Reconciliation |
| --- | --- | --- |
| QA-A01–QA-A08 | MATCHED | Owner checks 07, 03, 09–14 cover the eight scenario outcomes; persisted runs corroborate the final outputs. |
| QA-F01–QA-F06 | MATCHED | Exact persisted amounts corroborate quantity, duplicate, price, unknown, clean and combined semantics. |
| QA-H01 | PARTIAL | Owner checks 21–22 verify hold approval/execution, but the original specified a fresh RO-01 attempt and two named audit entries. |
| QA-H02 | MATCHED | Owner check 08 and RO-01 rejected proposal/audit support rejection without the proposed mutation. |
| QA-H03 | PARTIAL | Owner check 05 verifies executed-state refresh, not the original approved-but-unexecuted refresh state. |
| QA-H04 | UNMATCHED | No owner check explicitly repeated the same execution request to verify idempotent response/audit count. Automated database coverage remains passing. |
| QA-H05 | MATCHED | Owner checks 06 and 24–26 cover fresh-session isolation after actions. |
| QA-S01 | PARTIAL | Genuine event-rich runs were observed, but the owner list does not explicitly record a mid-run screenshot before completion. |
| QA-S02 | MATCHED | Owner check 16 covers active server-confirmed cancellation. |
| QA-S03 | UNMATCHED | No owner check explicitly records a fresh run after cancellation. |
| QA-S04 | PARTIAL | Owner checks 05 and 17 cover persistence after refresh, but not event sequence/duplicate inspection. |
| QA-S05 | UNMATCHED | No owner check explicitly performed a browser offline/online interruption. |
| QA-X01 | PARTIAL | Owner check 28 covers cross-session case access, not the original cross-session run endpoint. |
| QA-X02 | UNMATCHED | No owner check explicitly attempted a foreign-session proposal decision. |
| QA-X03 | PARTIAL | Owner check 30 verifies missing CSRF on cancellation; the original also required missing guard and foreign Origin on a proposal decision. |
| QA-X04 | PARTIAL | Owner check 18 verifies expired-proposal rejection; modified/stale payload behavior is automated, not owner-operated here. |
| QA-X05 | UNMATCHED | No owner check explicitly searched browser payloads for credentials or private reasoning. Automated sanitization tests remain passing. |
| QA-X06 | PARTIAL | Owner checks 24–26 verify record/session isolation; shared-policy integrity was not separately recorded. |

## Closeout decision and retained issues

The owner-operated set covers every core scenario, consequential action, cancellation, session
boundary, unauthenticated access and CSRF rejection. The unmatched original cases remain
explicitly `NOT VERIFIED` as manual checks; they are not silently upgraded to `PASS`. Their
underlying controls have passing deterministic coverage, so they do not block the authorized
Phase 4 local frontend work. They remain manual regression targets for the later 30-test gates.

Phase 4 must correct the active-cancellation metrics presentation/persistence defect, historical
event reload, expired-proposal controls and the other F01–F08 UI defects without altering these
historical records.
