# Pre-deployment readiness

## Selected architecture

One Docker-built web service serves the compiled React application and FastAPI from one HTTPS
origin. One same-region managed PostgreSQL database stores all durable state; the MCP process uses
a separate read-only database credential. Container storage is disposable. Exactly one API worker
is enforced because investigation tasks are in-process; PostgreSQL still coordinates admission.

The local image `resolveops-ai:phase5` built successfully from [Dockerfile](../Dockerfile). The
multi-stage build uses the exact npm lock, the exact uv lock and the repository-local JSON shim,
then includes frontend assets, backend, migrations and MCP server in one runtime image.

## Required production configuration

Required: `APP_ENV=production`, `DATABASE_URL`, `MCP_READONLY_DATABASE_URL`,
`MCP_DATABASE_ROLE=resolveops_mcp_runtime`, a random
`SESSION_SIGNING_KEY`, explicit HTTPS `CORS_ORIGINS`, `LLM_PROVIDER=gemini`, `LLM_MODEL`,
`GEMINI_API_KEY`, `API_WORKERS=1`, platform `PORT`, and an exact `TRUSTED_PROXY_IPS` value.
Resource-limit settings may override the documented defaults. Secrets must be platform-managed,
never build arguments, frontend variables or repository files.

Startup performs `alembic upgrade head` and then starts Uvicorn on the platform port with one
worker. `/health` proves process liveness; `/ready` checks PostgreSQL. The platform must disable
response buffering for `text/event-stream`, allow connections for at least 180 seconds, terminate
HTTPS, and preserve cookies. Production interactive Swagger and ReDoc are disabled; OpenAPI JSON
remains available. Development `/docs` uses a route-specific CDN CSP while the global API policy
stays `default-src 'none'; frame-ancestors 'none'`. Server-side HTML/CSP behavior is tested; no
Phase 5 browser-render claim is made.

## Dependency and publication review

- `npm audit --audit-level=high`: zero vulnerabilities.
- `pip-audit --local`: no known vulnerabilities in registry-resolvable installed dependencies.
- `orjson==3.13.1+resolveops.1` is a local, source-reviewed compatibility package, not a PyPI
  binary. It implements only the LangGraph-used API over Python `json`, avoiding the previously
  affected native package; its unit test and locked Docker installation pass. Registry auditing
  does **not** vulnerability-audit this local implementation. Keep or replace it only after the
  upstream advisory and transitive compatibility are re-evaluated.
- Publication and built-frontend scans found zero credential-pattern files. `.env`, keys,
  databases, logs, test output and build artifacts are ignored/excluded from the Docker context.

## Deployment authorization checklist

Owner authorization is still required to commit/push or publish source, create the hosting service
and managed database, accept any paid plan, configure provider/cloud credentials, run production
migrations, enable the public URL, perform live Gemini smoke tests, set spend alerts and execute the
Phase 6 manual test plan. Before traffic, verify exact proxy IPs, HTTPS/cookie behavior, CORS origin,
SSE buffering, cold start, persistent restart recovery, database backups/retention and provider
quota. No resources were provisioned in Phase 5.
