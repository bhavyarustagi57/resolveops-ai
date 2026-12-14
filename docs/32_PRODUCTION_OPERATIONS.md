# Production operations

## Routine operation

Render PostgreSQL is authoritative. Container files are disposable. The application runs one API
worker and at most two investigations concurrently. Admission counts and run state live in
PostgreSQL, so they survive restart and deployment overlap. Provider attempt, tool, token and
deadline limits remain bounded, but they do not guarantee provider spend.

Use `/health` for process liveness and `/ready` for service readiness. Search Render logs by its
`Rndr-Id` and the application's sanitized `X-Request-ID`; then use the authorized investigation ID
to inspect persisted events. Logs must never include prompts, cookies, provider bodies or secrets.

## Restart and recovery

On SIGTERM the manager cancels owned tasks and records `INTERRUPTED/PROCESS_SHUTDOWN`. Startup marks
abandoned queued/running work `INTERRUPTED/PROCESS_RESTART`. Investigations are not automatically
resumed. Approved proposals are never automatically executed. The session signing key must remain
stable across ordinary restarts or existing cookies become invalid.

Owner restart check: after saving a harmless production setting, observe one redeploy, confirm
`/ready`, confirm a previous synthetic business record still exists in the same browser session,
and confirm no approved action executed itself. Phase 8 owner testing passed this recovery and
persistence check and separately verified the PostgreSQL-backed hourly quota survived deployment.

## Redeployment and rollback

Before redeploy: record the live commit, confirm database availability, inspect migration direction,
and retain a known-good commit. Render builds a new instance and only routes traffic after health
checks. The old instance receives SIGTERM after cutover.

Rollback triggers include failed readiness, new 5xx responses, blank frontend, authorization/RLS
failure, data-integrity error or secret exposure. Stop provider-facing manual testing, select the
previous successful Render deploy (free service retains only two previous rollbacks), and verify
root, `/health`, `/ready`, 401 behavior and persistence. Do not downgrade a database unless the
migration has an explicitly reviewed safe downgrade. The current initial migration is additive;
its destructive downgrade is not an operational rollback procedure.

An MCP identity mismatch is a security-stop condition. Suspend the public service immediately if
`session_user` or `current_user` differs from `resolveops_mcp_runtime`, if the role can inherit or
set an administrator/owner role, or if write/schema privileges or incomplete RLS are detected.
Never work around this by issuing `SET ROLE` while elevated membership remains available.

## Backup, expiry and incident limitations

Free PostgreSQL has no backups and expires 30 days after creation, followed by a 14-day paid-upgrade
grace period. The owner must record the expiration date and either accept loss of synthetic demo
state or explicitly authorize a paid upgrade/export before expiry. Free web services sleep after
15 idle minutes, may take roughly one minute to wake, and can restart at any time. Do not generate
artificial keep-alive traffic.

If a credential might have leaked: disable public activity, rotate the affected Render/Gemini or
session credential, redeploy, verify logs and Git history without printing the value, and invalidate
sessions when the signing key changes. A credential reaching GitHub is compromised even if later
deleted from the working tree.
