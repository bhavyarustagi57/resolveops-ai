# Phase 5 security threat model

Scope: the anonymous synthetic-data demonstration, its FastAPI/React boundary, PostgreSQL,
Gemini adapter and private MCP subprocess. This is a prioritized model, not a claim of complete
protection.

| Threat | Existing safeguard | Phase 5 correction / remaining exposure | Verification |
| --- | --- | --- | --- |
| Anonymous visitor or malicious demo session | Opaque random token, signed HttpOnly cookie, database expiry and server-side session lookup | Global session capacity and creation-window limits now use a PostgreSQL advisory transaction lock. Edge/WAF limits remain a Phase 6 defense-in-depth choice. | Expired, tampered, missing and creation-limit API tests |
| Cross-session identifier substitution | Every case, run, finding, proposal and audit query binds `session_id`; composite database constraints and RLS protect the MCP reader | No gap found. A public identifier is not authority. | Cross-session API, proposal and repository tests |
| Prompt injection in procurement evidence | System/data separation, untrusted flags, bounded text, allowlisted MCP tools, strict schemas and server-owned scope | Prompt wording is not trusted as the enforcement boundary. | RO-08 fixtures, retrieval bounds and schema tests |
| Unauthorized tool execution | Discovered allowlist, validation on both MCP boundaries, read-only database role; no arbitrary SQL, filesystem, network or action tool | MCP subprocess receives a minimal environment. | Protocol, readonly and unauthorized-argument tests |
| Manipulated financial findings | Exact Decimal reconciliation, typed component/total claims, evidence references and one bounded repair | Unknown exposure remains unknown; invalid output terminates safely. | Financial/material/finalization regression tests |
| Unauthorized approval or replay | Human decision is separate from execution; digest, evidence version, expiry, row locks and idempotency are enforced on the backend | Frontend confirmation is supplementary only. | Rejection, stale, replay, rollback and concurrent execution tests |
| API/Gemini quota abuse | Per-run calls/tools/tokens/time bounded; three provider attempts | Shared global active-run cap and per-session hourly run cap added. Application tokens are not a provider billing guarantee. | Admission, provider and budget tests |
| Credential leakage | Backend-only environment, ignored secret files, redaction, minimal MCP environment and no raw prompts/provider bodies in logs | Deployment operator must use platform secrets and review Git staging. | Publication scan: zero candidate files; built bundle: zero provider-key patterns |
| Resource exhaustion | Pagination bounds, evidence/result limits, cancellation and deadline | 64 KiB request bodies, 180-second SSE lifetime, 100 active sessions, 20 session creations/minute, two active investigations globally and ten investigations/session/hour by default | Focused limit tests |
| Deployment misconfiguration | Required database setting, lockfiles and health/readiness | Production now rejects placeholder signing keys, incomplete provider/MCP settings, non-HTTPS or wildcard CORS and worker counts other than one. Interactive docs are disabled. | Production settings tests and local image build |

## Trust boundaries and accepted limitations

The reverse proxy terminates HTTPS and supplies forwarding metadata only from addresses explicitly
configured in `TRUSTED_PROXY_IPS`; application admission does not trust `X-Forwarded-For`. The
initial deployment is deliberately one backend worker because async investigation tasks are owned
in process. PostgreSQL advisory locks make admission decisions shared and restart-safe, but task
ownership is not multi-worker safe. Public launch still requires operator-approved platform edge
protection, spend alerts, secret injection and a production-origin review.
