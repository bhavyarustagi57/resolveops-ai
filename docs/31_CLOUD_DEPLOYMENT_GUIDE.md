# Cloud deployment guide

Status: hardened replacement service live at
`https://resolveops-ai-hardened-f9572ae.onrender.com`; original service suspended. The deployed
commit is `83c716aaf0a4c8a3eeb52453552286960fe8e701` via deployment
`dep-dcfuiorncjis73erp9dg`, live since 14 December 2026 at 6:35:41 PM IST. Auto-deploy remains
disabled.

## Architecture and current cost choice

Use one Render Docker web service, one same-region Render PostgreSQL database, and Gemini from the
backend only. FastAPI serves the compiled React assets and owns one worker; each investigation owns
a private stdio MCP subprocess. MCP has no network listener. PostgreSQL is the only durable store.

The provisional choice is Render Free for both resources: USD 0 base cost. Current official limits
include 512 MB web-service memory, idle spin-down after 15 minutes, roughly one-minute cold starts,
750 shared free instance-hours/month, and ephemeral container files. Free PostgreSQL has 256 MB
memory, 1 GB storage, 100 connections, no backups or managed pooling, expires after 30 days, and is
deleted after a further 14-day upgrade grace period. Render may restart either free resource.
Current smallest always-on alternatives are USD 7/month for the web service and USD 6/month for
PostgreSQL, before storage/bandwidth/taxes. No paid plan may be selected without owner approval.

Official references: <https://render.com/docs/free>, <https://render.com/pricing>,
<https://render.com/docs/docker>, <https://render.com/docs/health-checks>.

## Publication and provisioning order

1. Publish the reviewed source to an owner-approved GitHub repository.
2. Create a free PostgreSQL database in the selected Render region.
3. Preserve the initial database credential as `DATABASE_URL`. Do not use a Render rotation
   credential for MCP: it can retain administrator membership and a startup role setting. With the
   service suspended, use the reviewed bootstrap utility to create the independent SQL LOGIN role
   `resolveops_mcp_runtime`, then preserve its internal URL as `MCP_READONLY_DATABASE_URL`. Both
   URLs must target the same database and neither is pasted in chat or logs.
4. Create one free Docker web service from the reviewed repository and same region. Set `/ready` as
   its HTTP health-check path.
5. Enter production variables directly in Render. Do not use a Blueprint for secrets.
6. Deploy only after the runtime role exists and its URL is configured. The container runs
   `alembic upgrade head` before Uvicorn. Revision `9c42a6d1e8f0` retargets narrow `SELECT` grants
   and session RLS to `resolveops_mcp_runtime`; startup then verifies actual identities, role flags,
   memberships, grants, ownership and RLS state.
7. Inspect sanitized build/startup logs and perform only the non-model smoke checks in Prompt 9.

Render internal URLs are used for both database credentials. Standard `postgresql://` URLs are
normalized to the installed Psycopg 3 dialect by application configuration. External database
access should be disabled after setup unless a specific owner-approved recovery workflow needs it.

## Production environment variables

| Variable                          | Purpose                                                | Required | Secret | Safe value/instruction                                                                                                           |
| --------------------------------- | ------------------------------------------------------ | -------- | ------ | -------------------------------------------------------------------------------------------------------------------------------- |
| `APP_ENV`                         | Enables production validation, secure cookies and HSTS | Yes      | No     | `production`                                                                                                                     |
| `DATABASE_URL`                    | Application/migration PostgreSQL credential            | Yes      | Yes    | Initial same-region internal Render URL; enter in Render only                                                                    |
| `MCP_READONLY_DATABASE_URL`       | Dedicated RLS/read-only MCP credential                 | Yes      | Yes    | Internal URL for SQL-created username `resolveops_mcp_runtime`; same database; no identity-changing query parameters             |
| `MCP_DATABASE_ROLE`               | Expected authenticated and effective MCP identity      | Yes      | No     | `resolveops_mcp_runtime`                                                                                                         |
| `SESSION_SIGNING_KEY`             | Signs anonymous session cookies                        | Yes      | Yes    | New cryptographic random value of at least 32 bytes; stable across restarts                                                      |
| `CORS_ORIGINS`                    | Trusted browser origin and mutation-origin allowlist   | Yes      | No     | Exact deployed HTTPS origin; no wildcard or localhost                                                                            |
| `LLM_PROVIDER`                    | Provider selection                                     | Yes      | No     | `gemini`                                                                                                                         |
| `LLM_MODEL`                       | Owner-verified Gemini model identifier                 | Yes      | No     | Existing verified model unless the owner authorizes a change                                                                     |
| `GEMINI_API_KEY`                  | Backend provider credential                            | Yes      | Yes    | Enter directly in Render; never expose to frontend/build arguments                                                               |
| `API_WORKERS`                     | Enforces in-process task ownership                     | Yes      | No     | `1`                                                                                                                              |
| `TRUSTED_PROXY_IPS`               | Uvicorn proxy-hop trust                                | Yes      | No     | `*` only on Render, whose load balancer is the sole path to the internal port; client IP is not used for authorization or limits |
| `PORT`                            | Render-assigned listening port                         | Platform | No     | Supplied by Render; do not override unless required                                                                              |
| `SESSION_MAX_AGE_SECONDS`         | Cookie/database session lifetime                       | Optional | No     | `86400`                                                                                                                          |
| `MAX_ACTIVE_DEMO_SESSIONS`        | Active session capacity                                | Optional | No     | `100`                                                                                                                            |
| `SESSION_CREATION_LIMIT`          | Global session creations per window                    | Optional | No     | `20`                                                                                                                             |
| `SESSION_CREATION_WINDOW_SECONDS` | Session window                                         | Optional | No     | `60`                                                                                                                             |
| `MAX_ACTIVE_INVESTIGATIONS`       | Shared concurrent investigations                       | Optional | No     | `2`                                                                                                                              |
| `SESSION_INVESTIGATION_LIMIT`     | Investigations per session/window                      | Optional | No     | `10`                                                                                                                             |
| `INVESTIGATION_WINDOW_SECONDS`    | Investigation quota window                             | Optional | No     | `3600`                                                                                                                           |
| `RUN_MAX_MODEL_CALLS`             | Logical model-call budget                              | Optional | No     | `10`                                                                                                                             |
| `RUN_MAX_TOOL_CALLS`              | MCP tool-call budget                                   | Optional | No     | `12`                                                                                                                             |
| `RUN_MAX_REPORTED_TOKENS`         | Reported-token termination budget                      | Optional | No     | `24000`; do not increase without authorization                                                                                   |
| `MODEL_MAX_OUTPUT_TOKENS`         | Per-call output bound                                  | Optional | No     | `1600`                                                                                                                           |
| `RUN_TIMEOUT_SECONDS`             | Investigation deadline                                 | Optional | No     | `120`                                                                                                                            |
| `MAX_REQUEST_BODY_BYTES`          | HTTP body cap                                          | Optional | No     | `65536`                                                                                                                          |
| `SSE_MAX_CONNECTION_SECONDS`      | SSE connection cap                                     | Optional | No     | `180`                                                                                                                            |

`TEST_DATABASE_URL`, `POSTGRES_*`, `MCP_DB_*`, `API_HOST`, `API_PORT` and `OPENAI_API_KEY` are not
needed by the Render web service. Application-level limits are not guaranteed Gemini billing caps.

## Deployment verification gate

Record the actual repository URL, commit SHA, Render service URL, database migration revision and
resource creation time only after observing them. Production must first pass
`scripts/verify_production_database_security.py` as the runtime role, then show frontend assets, `/health`,
database-backed `/ready`, 401 for an unauthenticated protected API, secure cookie flags and security
headers. Owner manual QA subsequently observed production investigation SSE and persistence. This
does not complete Test 28's authenticated invalid-Origin check or Test 30's hourly quota persistence
check. Never start an investigation during engineering smoke checks.

## Restricted-role bootstrap and rollback gate

Run `scripts/bootstrap_production_mcp_role.py` only after explicit production-SQL approval. It
accepts the administrator URL and new runtime password through hidden prompts, creates no business
records and never prints either secret. Store the resulting internal runtime URL directly in the
password manager and Render. Do not delete or rotate the administrator credential.

If bootstrap, migration or runtime verification fails, keep the web service suspended. Do not
resume with the elevated Render-managed `resolveops_mcp` credential. A code rollback may restore
the previous migration only while the service remains suspended; retain the SQL-created role until
all grants and dependencies are reviewed. Dropping the role is a separate destructive action.

Construct the runtime internal URL only with
`scripts/copy_runtime_internal_database_url.py`. The helper accepts both secrets through hidden
prompts, writes no file and prints no URL. It places the value on the Windows clipboard only long
enough to save it in the password manager, then clears the clipboard on Enter. Retrieve it from the
password manager for the separately authorized Render environment update.
