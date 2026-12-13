# Human approval and execution

The model can only propose. It cannot set approval state, identify the reviewer, or invoke a
business mutation. The server persists an inert `PENDING_APPROVAL` proposal only after local
evidence, money, policy, and allowlist validation.

## Exact proposal binding

Each proposal is scoped to one demo session, case, and originating run. It stores the action type,
validated parameters, evidence and policy references, evidence version, expiry, and a SHA-256
digest of canonical JSON. The browser must submit the displayed digest. Approval locks the
proposal and case, then rejects missing, foreign, expired, stale, modified, cancelled, or already
resolved proposals. An idempotency key permits an exact replay and conflicts with a different
decision.

Mutation routes require `X-ResolveOps-CSRF: 1`; when an Origin is present it must match the local
allowlist. The signed HttpOnly session cookie remains the authorization identity. The model never
controls any of these values.

## Transactional executor

Only three established synthetic actions are executable:

- `HOLD_INVOICE` changes the session-owned invoice to `ON_HOLD` and case to `ACTION_EXECUTED`.
- `FLAG_DUPLICATE` changes the invoice to `FLAGGED_DUPLICATE` and case to `ACTION_EXECUTED`.
- `CREATE_REVIEW_TASK` changes the case to `REVIEW_REQUIRED`.

`POST /api/v1/proposals/{proposal_id}/execution` locks the proposal, case, and invoice; revalidates
authorization, approval, digest, expiry, evidence version, and cancellation; performs the business
change; and writes its before/after audit event in the same database transaction. An exception
rolls the transaction back. Repeating a completed execution returns the recorded result without a
second mutation or audit event.

Shared reference policies are never changed. Every write targets records cloned into the current
demo session, so another evaluator's session is unaffected. This demo never transfers money,
changes bank details, or contacts a supplier.

## Decision routes

| Method and route                                 | Result                              |
| ------------------------------------------------ | ----------------------------------- |
| `GET /api/v1/investigations/{run_id}/proposal`   | Exact persisted proposal            |
| `POST /api/v1/proposals/{proposal_id}/decisions` | Persistent approve/reject decision  |
| `POST /api/v1/proposals/{proposal_id}/execution` | Approved deterministic transaction  |
| `GET /api/v1/cases/{case_id}/audit-events`       | Persistent human/system audit trail |
