# Phase 6 deployment report

Date: 12 December 2026 (IST). Scope: Prompt 9.

## Current checkpoint

The repository was published and the free Render service deployed successfully, but the service is
now deliberately suspended at a security gate. Production verification found that the
Render-managed `resolveops_mcp` rotation credential authenticated correctly while PostgreSQL set
`current_user` to `resolveops_admin`; direct administrator membership had both INHERIT and SET and a
global role setting selected the administrator. This defeated the intended MCP privilege and RLS
boundary. No data exposure or mutation was observed, but public operation remains blocked.

A local correction is prepared: an independently SQL-created `resolveops_mcp_runtime` LOGIN role,
an RLS/grant migration, identity-override rejection, explicit read-only transactions and fail-closed
runtime identity/privilege validation. Production SQL, commit, push and redeployment remain pending
separate owner approval.

| Fact | Actual value |
| --- | --- |
| GitHub repository | `bhavyarustagi57/resolveops-ai` (public) |
| Public application URL | `https://resolveops-ai-zycm.onrender.com` (service suspended) |
| Deployed commit | `eaedc4d096dbc627e94cdf5aeff7a4123371ef9e` |
| Database migration | `9c42a6d1e8f0` applied and verified |
| Render web/database plan | Free web and Free PostgreSQL, Singapore |

## Acceptance status at security checkpoint

| Criterion | Status | Evidence |
| --- | --- | --- |
| I01 | PASS | Docker/startup/configuration/migrations inspected |
| I02 | PASS | Current Render free/paid costs and limits documented |
| I03 | PASS | 177 candidate paths reviewed; sanitized scan found only `.env.example` placeholder; personal paths removed |
| I04 | PASS | Public repository and deployed commit observed |
| I05 | PASS | Post-fix `resolveops-ai:phase6-prepublish` Docker image built successfully |
| I06–I10 | PASS | Free resources, build, migration and initial deployment observed |
| I11–I16 | PASS | Root/assets, health/readiness, auth boundary, CORS, headers and secure cookie verified without model calls |
| I17 | PASS | SQL-created runtime role, exact grants, read-only transaction and live RLS isolation verified; deployment configuration still pending |
| I18 | PASS | Free resource configuration observed; service intentionally suspended |
| I19 | PASS | Quota/spend limitations documented; no billing changes |
| I20–I22 | PASS | Persistence, recovery, rollback, expiry and no-backup limits documented |
| I23 | PASS | Exactly 30 owner-operated cases prepared, all NOT TESTED |
| I24 | PASS | Zero live Gemini calls and zero manual-QA automation |
| I25 | BLOCKED | Final deployment evidence awaits restricted-role migration and verification |

Phase 6 remains open. Prompt 10 is not authorized.
