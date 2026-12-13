# Security and operational limitations

Updated: 14 December 2026 (IST).

ResolveOps AI is an anonymous synthetic-data demonstration, not a system for real procurement,
payments or regulated financial information. This register separates implemented safeguards,
verified evidence and residual limitations.

## Data and identity

| Area               | Implemented safeguard                                                                 | Verification / limitation                                                   |
| ------------------ | ------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| Demonstration data | All companies, documents, fingerprints and amounts are fictional                      | No real supplier, bank or payment data should be entered                    |
| Browser session    | Strong opaque token, signed HttpOnly cookie, server-side expiry and stored token hash | Anonymous sessions are not employee identities or enterprise authentication |
| API isolation      | Repository queries bind the current `session_id`; foreign IDs return no data          | Automated and owner cross-session checks passed                             |
| MCP isolation      | Transaction-local session scope plus PostgreSQL RLS                                   | Empty/different scope returned no rows in production verification           |
| Cookie security    | `Secure` in production, HttpOnly, SameSite=Lax and one-day default lifetime           | A disclosed cookie may remain usable until server expiry/revocation         |

## Tool and model boundaries

- Eleven allowlisted tools are read-only, schema-validated and exposed through the official MCP
  SDK over private stdio. There is no arbitrary SQL, shell, filesystem, network or action tool.
- Every run gets a new scoped MCP subprocess. It does not inherit the Gemini key, session-signing
  key or application database credential.
- Production uses `resolveops_mcp_runtime`: LOGIN, NOINHERIT, default read-only transactions, no
  role memberships, no schema/role/database creation and narrow SELECT grants.
- Retrieved text—including the RO-08 supplier note—is untrusted data. It cannot change tool,
  evidence, financial or authorization rules.
- Gemini can select tools and draft findings, but server validators control evidence references,
  material coverage, exact money and action eligibility.

Model outputs remain variable. A schema-valid response can still be incomplete or unsupported and
will be rejected. The validators reduce risk but cannot establish suitability for real financial
operations.

## Consequential-action safety

The model cannot approve or execute. A persisted proposal binds the current session, case, run,
evidence version, expiry and canonical digest. Mutation routes require the signed session plus
CSRF/Origin controls. Approval/rejection uses row locks and idempotency. Execution is a separate
request that revalidates the proposal and writes the synthetic change and audit record atomically.

Only three mutations exist: hold a synthetic invoice, flag a synthetic duplicate or mark a case for
internal review. The application never transfers money, edits supplier-bank details or contacts a
supplier.

## Web and secret controls

| Control         | Current state                                                                   |
| --------------- | ------------------------------------------------------------------------------- |
| CORS            | Exact production HTTPS origin; no wildcard                                      |
| CSRF            | Required `X-ResolveOps-CSRF` header on mutations                                |
| Origin          | Allowed-origin check in backend mutation guard                                  |
| Headers         | CSP, HSTS, frame denial, no-sniff, no-referrer and restricted permissions       |
| Request limits  | 64 KiB body cap and bounded pagination/results                                  |
| Secrets         | Server environment only; ignored `.env`; no raw provider bodies/prompts in logs |
| Production docs | OpenAPI UI disabled in production                                               |

Missing-CSRF rejection was verified twice in production. The strict Test 28 path—an authenticated
invalid-Origin decision against an owned pending proposal followed by proposal, digest, invoice and
audit integrity checks—remains unverified manually. Automated evidence does not replace it.

## Resource and reliability limits

| Limit                                 |                  Default |
| ------------------------------------- | -----------------------: |
| Active demo sessions                  |                      100 |
| Session creations                     |        20 per 60 seconds |
| Active investigations                 |                        2 |
| Investigations per session            |     10 per 3,600 seconds |
| Model calls per run                   |                       10 |
| MCP calls per run                     |                       12 |
| Reported-token budget                 |                   24,000 |
| Provider attempts per logical request | 3 for retryable 5xx only |
| Investigation deadline                |              120 seconds |
| Structured-output repairs             |                        1 |
| SSE connection lifetime               |              180 seconds |

Counts are PostgreSQL-backed and designed to persist across application restart. The owner has not
completed the production eleventh-start rejection or confirmed its persistence across a deployment;
that part of Test 30 remains NOT EVALUATED. Application limits are not guaranteed provider billing
caps.

Cancellation is cooperative around model/tool boundaries. Provider work already accepted may still
consume quota. Completed known usage is retained; usage from an interrupted call can remain partial
or unavailable. Model latency is not the complete end-to-end duration.

## Hosting and external dependencies

- Render Free web services can spin down and cold-start. The container filesystem is ephemeral.
- The free PostgreSQL instance has limited memory/storage/connections, no managed backup and an
  expiry lifecycle. The observed database expiration date is 11 January 2027.
- Gemini availability, quotas, model lifecycle, latency and response quality are external.
- One Uvicorn worker owns active tasks in process. Horizontal scaling requires a durable worker
  queue/ownership design.
- The production application depends on the current Render service/database and is not guaranteed
  to remain available beyond their free-resource lifecycle.

## Incomplete Phase 6 verification

Phase 6 has 28 fully passed owner-operated tests and two partial tests:

1. Test 28: missing-CSRF passed; authenticated invalid-Origin and subsequent pending-proposal
   integrity remain unverified.
2. Test 30: recovery, persistence and financial consistency passed; hourly quota rejection and
   quota persistence across deployment remain unverified.

Phase 6 must not be described as 30/30 passed or formally accepted.

## Browser B session incident

During owner QA, a synthetic Browser B session cookie was disclosed. Its associated case,
investigation and proposal identifiers are retained in the engineering journal, but the cookie and
signing key are not reproduced. Targeted server-side invalidation was blocked because secure
write-capable production database access was unavailable after the temporary external allowlist was
removed. Security controls were not weakened to perform the mutation.

The session is therefore recorded as **unrevoked**. Clearing a local clipboard, browser reference or
script does not invalidate the server-side session. The cookie must not be reused.

## Future improvements, not implemented claims

- Complete the two outstanding owner-operated production checks using a safe method.
- Add direct automated regression for invalid-Origin proposal integrity and per-session hourly quota
  persistence across process restart.
- Add authenticated organizational identity and role-based access before multi-user use.
- Move active investigations to a durable queue before horizontal scaling.
- Use paid database backup/retention and formal recovery testing before persistent real workloads.
- Add edge rate limiting, spend alerts and provider-cost monitoring.
- Expand financial rules for taxes, FX, tolerances, allocations and multi-document production cases.
- Establish a formal session-revocation workflow that preserves historical audit evidence.
