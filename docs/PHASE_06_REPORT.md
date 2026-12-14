# Phase 6 deployment and manual QA closeout

Date: 13 December 2026 (IST). Scope: Prompt 9.

## Final Phase 8 addendum — 14 December 2026

Phase 6 is now **30/30 PASS**. The two boundaries recorded as partial in the original closeout below
were completed through owner-operated Phase 8 testing:

- Test 28: a fresh isolated in-memory helper returned HTTP 403 `CSRF_REQUIRED` and HTTP 403
  `ORIGIN_REJECTED`; the owned proposal, digest, invoice, case and audit state remained unchanged.
- Test 30: the configured per-session hourly rejection was observed and persisted across the
  authorized deployment using the same morning session.

The original 28-pass/2-partial narrative is retained below as a dated checkpoint rather than
rewritten. Final automated regression is separately 212/212 backend plus 41/41 frontend. The
disclosed Browser B session remains unrevoked and its natural expiry is not independently verified.

## Production checkpoint

The hardened replacement service is live at
`https://resolveops-ai-hardened-f9572ae.onrender.com` on commit
`9e8b38574e5801f821a6f94af1e6d2e6bf389f6c`. Render auto-deploy remains disabled and the
original service remains suspended. The production MCP connection uses the independently created
`resolveops_mcp_runtime` role. Its authenticated/effective identity, read-only transaction mode,
restricted flags, absence of administrator membership, exact SELECT scope and RLS isolation were
verified before the replacement service was exposed.

The established non-LLM deployment smoke passed health, readiness, PostgreSQL connectivity,
frontend availability, exact-origin CORS, security headers, unauthenticated rejection, secure
session cookies, authenticated reads, eight seeded cases in an isolated session and fail-closed MCP
startup safeguards. The production title is `ResolveOps AI · Procurement Operations`.

## Owner-operated manual QA result

The owner completed 28 of the 30 tests in full. Tests 28 and 30 are **PARTIAL**, so this result must
not be represented as 30/30 passed.

| Result           | Count | Evidence boundary                                      |
| ---------------- | ----: | ------------------------------------------------------ |
| Fully passed     |    28 | Owner-operated production checks                       |
| Partially passed |     2 | Tests 28 and 30; remaining boundaries below            |
| Fully failed     |     0 | No test remains wholly failed, but partial is not pass |

### Test 28 — CSRF and consequential-action safeguards: PARTIAL

- Production manual evidence: missing-CSRF rejection was verified twice.
- Still unverified in production: an authenticated decision request with a valid CSRF header and an
  invalid `Origin` returning HTTP 403/`ORIGIN_REJECTED`, followed by confirmation that the owned
  pending proposal, action digest, invoice and audit state did not change.
- Failed verification attempts were preserved honestly:
  1. Firefox Edit and Resend did not permit changing the `Origin` header.
  2. The first Windows PowerShell 5.1 attempt failed because `finally` was parsed as an unknown
     command at `locate_ro02`; it started zero investigations.
  3. The standalone PowerShell attempt failed at `locate_ro02` with sanitized
     `NETWORK_REQUEST_FAILED`, no HTTP status and zero investigation-start requests.
  4. The Python standard-library `--preflight` timed out while creating its fresh session and
     started zero investigations. Its `--run` mode was not executed.
- Automated evidence: the integration suite proves a missing CSRF decision request returns 403 and
  separately proves digest, session and authorization controls. It does **not** directly assert the
  `ORIGIN_REJECTED` path or unchanged owned-proposal/business state after that rejection. Automated
  evidence therefore does not replace the outstanding production check.

### Test 30 — recovery, resource limit and final accessibility: PARTIAL

- Production manual evidence: deployment/cold-start recovery, health/readiness, persistence of
  investigations and audit records, all eight cases, and financial consistency were verified.
- Still unverified in production: the eleventh investigation in one session within the configured
  hour returning HTTP 429/`INVESTIGATION_RATE_LIMITED`, and that same quota remaining effective
  across a deployment.
- Automated evidence: tests cover session-creation HTTP 429, application-wide active-investigation
  HTTP 429 and provider HTTP 429 classification. The admission implementation stores per-session
  counts in PostgreSQL under an advisory transaction lock, but there is no direct automated
  regression for the ten-per-hour rejection or quota persistence across application deployment.
  Design/code evidence is not substituted for the missing production observation.

## F09–F13 production retests

The owner retested all five corrections in production and reported each as passed:

- F09 preserved factual model/MCP progress and known partial usage after cancellation.
- F10 retained executed/rejected/cancelled terminal proposal states after their deadlines.
- F11 displayed effective expiry consistently across investigation and decision surfaces.
- F12 separated verified reconciliation exposure from supported duplicate-payment exposure.
- F13 displayed the production browser title without the former Local QA label.

The complete offline regression result for the deployed patch was **237/237**: 197 backend and 40
frontend tests. Ruff lint/format, ESLint, Prettier, TypeScript checking, production builds and the
Linux restricted-MCP boundary also passed. This automated result supports the implementation but is
reported separately from the owner-operated production QA totals.

## Outstanding security observation

The Browser B synthetic demo-session cookie associated with case
`037adb7b-70ad-48cf-bb7a-58dac780238d`, investigation
`3a95668c-baae-4c0a-b958-b6164dae93d5` and proposal
`4f7440fc-2413-4589-9d68-68ee037fa196` was disclosed during owner QA. No cookie or signing-key
value is retained in the repository. Targeted invalidation could not be performed because secure
production database access was unavailable after the external allowlist was removed; access
controls were not weakened to work around that restriction. The session is therefore recorded as
**unrevoked**, must not be reused, and remains an open security observation. Its historical
investigation, proposal, event and audit records remain preserved.

## Uncommitted manual helper review

`scripts/manual_test_28.py` is the only uncommitted helper. It uses Python 3.12 standard-library
HTTP and in-memory cookie handling, has separate zero-investigation `--preflight` and one-run
`--run` modes, never calls the execution endpoint and emits sanitized diagnostics. Offline syntax
and contract checks passed, but the only production preflight timed out at session creation.

Recommendation: **retain it uncommitted and revise it before publication**. It is safer and more
diagnostic than the failed browser/PowerShell approaches, but it is not production-proven and
should not enter Git until its timeout/connectivity behavior is reviewed and an owner-run preflight
succeeds. The superseded PowerShell helper has already been removed and should remain removed.

## Phase 6 exit and Phase 7 readiness

Phase 6 has strong deployment, security, regression and owner-QA evidence, but its required 30-test
public manual gate is not complete. Formal Phase 6 acceptance is therefore **NO-GO** until the two
remaining Test 28 and Test 30 boundaries are observed or explicitly accepted as documented residual
risks by the owner.

Phase 7 Prompt 10 is a **CONDITIONAL GO for documentation and evaluation work only** because that
phase can accurately publish evidence and limitations. It must preserve the 28-pass/2-partial
result, the unrevoked-session observation and the missing production checks. This assessment does
not authorize Prompt 10, does not close Phase 6 and is not a GO for final submission or Phase 8.
