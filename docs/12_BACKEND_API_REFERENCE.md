# Backend API reference

The local API is served at `http://127.0.0.1:8001`. Interactive OpenAPI documentation is at `/docs`, and the machine-readable contract is at `/openapi.json`.

## Session boundary

`POST /api/v1/sessions` creates a database-backed demo session and returns only its ID and expiry. The opaque session token is signed and stored in the `resolveops_session` cookie with `HttpOnly`, `SameSite=Lax`, a bounded age, and `Secure` in production. The database stores only a hash of the opaque token. Every protected query combines the authenticated session ID with the requested resource ID; a foreign case ID returns the same 404 as a missing case.

## Endpoints

| Method and path                                    | Authentication           | Result                                                                |
| -------------------------------------------------- | ------------------------ | --------------------------------------------------------------------- |
| `GET /health`                                      | No                       | Process health                                                        |
| `GET /ready`                                       | No                       | Actual `SELECT 1` database readiness                                  |
| `POST /api/v1/sessions`                            | No                       | Create isolated session, seed eight cases, set cookie                 |
| `GET /api/v1/dashboard`                            | Cookie                   | Case counts and latest validated reconciliation-component exposure    |
| `GET /api/v1/cases`                                | Cookie                   | Paginated case summaries                                              |
| `GET /api/v1/cases/{caseId}`                       | Cookie                   | Session-scoped case detail                                            |
| `GET /api/v1/cases/{caseId}/invoice`               | Cookie                   | Invoice and lines                                                     |
| `GET /api/v1/cases/{caseId}/purchase-order`        | Cookie                   | Related order and lines                                               |
| `GET /api/v1/cases/{caseId}/goods-receipts`        | Cookie                   | Zero or more receipts and quantities                                  |
| `GET /api/v1/cases/{caseId}/payments`              | Cookie                   | Relevant historical payment evidence                                  |
| `GET /api/v1/cases/{caseId}/supplier`              | Cookie                   | Supplier name, masked bank fingerprint, and explicitly untrusted note |
| `POST /api/v1/cases/{caseId}/investigations`       | Cookie + mutation guards | Queue one investigation                                               |
| `GET /api/v1/cases/{caseId}/investigations`        | Cookie                   | Persistent attempt history                                            |
| `GET /api/v1/investigations/{runId}`               | Cookie                   | Run state, metrics and proposal summary                               |
| `GET /api/v1/investigations/{runId}/events`        | Cookie                   | Numbered SSE replay and live tail                                     |
| `POST /api/v1/investigations/{runId}/cancellation` | Cookie + mutation guards | Request cancellation                                                  |
| `GET /api/v1/investigations/{runId}/findings`      | Cookie                   | Validated findings only                                               |
| `GET /api/v1/investigations/{runId}/proposal`      | Cookie                   | Exact persisted proposal, if any                                      |
| `POST /api/v1/proposals/{proposalId}/decisions`    | Cookie + mutation guards | Approve or reject exact digest                                        |
| `POST /api/v1/proposals/{proposalId}/execution`    | Cookie + mutation guards | Execute approved synthetic action                                     |
| `GET /api/v1/cases/{caseId}/audit-events`          | Cookie                   | Session-scoped audit history                                          |

`GET /api/v1/cases` accepts `page` (minimum 1), `pageSize` (1–100), `search` (maximum 80 characters), and `status` (maximum 24 characters). Results are ordered by stable case label. Decimal money, prices, and quantities serialize as strings to preserve exact values.

## Error contract

All application and validation failures use one envelope:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": []
  }
}
```

The API uses 401 for a missing/invalid session, 404 for a missing or foreign case, 422 for malformed identifiers and query parameters, and a generic 500 response for unexpected errors. Internal stack traces and credentials are not returned.

Phase 5 adds structured 429 codes for demo-session capacity/creation rate and investigation
capacity/per-session rate, plus ASGI-level 413 rejection above the configured request-body limit.
Every response includes `X-Request-ID`. Development exposes `/docs` under a route-specific CSP;
production disables interactive documentation while retaining `/openapi.json`. SSE connections are
bounded by `SSE_MAX_CONNECTION_SECONDS` and remain replayable through persisted event sequence IDs.

The dashboard's `verifiedExposure` sums quantity and price discrepancy components from only the
latest validated run per case. It excludes superseded attempts, duplicate-payment claims,
missing-evidence unknowns and unquantified bank risk. Before a validated investigation exists it
is `0.00`; the raw sum of invoices is never described as exposure. `completedCaseCount` includes
the legacy `COMPLETED` case state and cases whose approved synthetic action reached
`ACTION_EXECUTED`.
