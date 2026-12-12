# ResolveOps AI

**Official project title**  
ResolveOps AI: An Agentic AI Platform for Intelligent Procurement Exception Management and Resolution

*From exception detection to resolution.*

**Status** — Phase 6 deployment preparation is complete locally and awaiting owner authorization
for GitHub publication and free Render resource creation. PostgreSQL, session-isolated synthetic
data, genuine MCP stdio, typed LangGraph, Gemini native tool selection, durable SSE replay,
confirmed cancellation, exact human approval, transactional synthetic actions, persistent audit
history, the responsive React/TypeScript enterprise workspace, bounded public admission, structured
diagnostics and a verified production container build are operational. Deployment remains an
owner-authorized Phase 6 activity; all 30 production manual-QA cases remain NOT TESTED.

ResolveOps AI is a procurement operations workspace. An AI agent chooses which business records and policies to inspect. The application calculates discrepancies, shows the evidence and proposed action, and applies eligible changes to synthetic records after human approval.

| Planning document | What it covers |
| --- | --- |
| [Assignment requirements](docs/01_ASSIGNMENT_REQUIREMENTS.md) | Assignment sources, R01–R18, and verification evidence |
| [Product specification](docs/02_PRODUCT_SPECIFICATION.md) | Users, eight scenarios, and acceptance criteria |
| [System architecture](docs/03_SYSTEM_ARCHITECTURE.md) | Application boundaries, events, and cancellation |
| [Database design](docs/04_DATABASE_DESIGN.md) | Records, constraints, and transactions |
| [Agent and MCP](docs/05_AGENT_AND_MCP_DESIGN.md) | Tool contracts, model decisions, and permissions |
| [UI and UX plan](docs/06_UI_UX_PLAN.md) | Screens, interaction, and accessibility |
| [Roadmap](docs/07_IMPLEMENTATION_ROADMAP.md) | Eight phases and 12 prompts |
| [Test and evaluation plan](docs/08_TEST_AND_EVALUATION_PLAN.md) | Test layers and three human verification gates |
| [Deployment plan](docs/09_DEPLOYMENT_PLAN.md) | Hosting, model credentials, and budget |
| [Risk register](docs/10_RISK_REGISTER.md) | Constraints and release risks |
| [Development journal](docs/DEVELOPMENT_JOURNAL.md) | Decisions, corrections, and evidence |
| [Phase 1 report](docs/PHASE_01_REPORT.md) | Environment, verification, and decision |
| [Synthetic dataset](docs/11_SYNTHETIC_DATASET_REFERENCE.md) | Fictional records, scenarios, and expected test outcomes |
| [Backend API](docs/12_BACKEND_API_REFERENCE.md) | Versioned endpoints, cookies, pagination, and errors |
| [Local development](docs/13_LOCAL_DEVELOPMENT_GUIDE.md) | Setup, migrations, tests, and safe reset commands |
| [Phase 2 backend report](docs/PHASE_02_PART_01_REPORT.md) | Infrastructure, provider, tests, and A01–A20 evidence |
| [Business tool catalog](docs/14_BUSINESS_TOOL_CATALOG.md) | Eleven allowlisted contracts and MCP-readiness boundaries |
| [Financial reconciliation](docs/15_FINANCIAL_RECONCILIATION.md) | Exact formulas, missing evidence, and duplicate/bank rules |
| [Policy retrieval](docs/16_POLICY_RETRIEVAL_DESIGN.md) | Deterministic ranking, security, alternatives, and limits |
| [Phase 2 completion report](docs/PHASE_02_PART_02_REPORT.md) | B01–B25 evidence and Phase 3 gate |
| [LangGraph agent architecture](docs/17_LANGGRAPH_AGENT_ARCHITECTURE.md) | Typed state, transitions and budgets |
| [MCP integration](docs/18_MCP_INTEGRATION_GUIDE.md) | Private stdio transport, discovery and scope |
| [Agent output and evidence](docs/19_AGENT_OUTPUT_AND_EVIDENCE.md) | Structured results, exact claims and proposals |
| [Agent observability](docs/20_AGENT_EXECUTION_AND_OBSERVABILITY.md) | Ordered events, persistence, usage and latency |
| [Agent security boundaries](docs/21_AGENT_SECURITY_BOUNDARIES.md) | Injection, credential and dependency controls |
| [Phase 3 Part 1 report](docs/PHASE_03_PART_01_REPORT.md) | Prompt 4 evidence and C01–C30 audit |
| [Streaming and cancellation](docs/22_STREAMING_AND_CANCELLATION.md) | SSE replay, task ownership, stop semantics and limits |
| [Human approval and execution](docs/23_HUMAN_APPROVAL_AND_EXECUTION.md) | Exact proposal binding and transactional actions |
| [Local QA interface](docs/24_LOCAL_QA_INTERFACE_GUIDE.md) | Browser workflow and restart instructions |
| [Phase 3 manual QA](docs/qa/PHASE_03_MANUAL_QA.md) | Owner-run checklist; reconciled results retain unmatched and partial items |
| [Phase 3 Part 2 report](docs/PHASE_03_PART_02_REPORT.md) | Prompt 5 evidence and D01–D30 audit |
| [Phase 4 Part 1 report](docs/PHASE_04_PART_01_REPORT.md) | Prompt 6 design-system and frontend foundation evidence |
| [Frontend architecture](docs/26_FRONTEND_ARCHITECTURE.md) | React boundaries, navigation, streaming and action safety |
| [Frontend integration and UX](docs/27_FRONTEND_INTEGRATION_AND_UX.md) | Prompt 7 contracts, lifecycle, financial and accessibility rules |
| [Phase 4 completion report](docs/PHASE_04_PART_02_REPORT.md) | Prompt 7 evidence and G01–G25 audit |
| [Security threat model](docs/28_SECURITY_THREAT_MODEL.md) | Phase 5 threats, safeguards and residual exposure |
| [Reliability and observability](docs/29_RELIABILITY_AND_OBSERVABILITY.md) | Limits, diagnostics, recovery and token review |
| [Pre-deployment readiness](docs/30_PRE_DEPLOYMENT_READINESS.md) | Container, configuration and deployment authorization gate |
| [Phase 5 report](docs/PHASE_05_REPORT.md) | Prompt 8 evidence and H01–H26 audit |
| [Cloud deployment guide](docs/31_CLOUD_DEPLOYMENT_GUIDE.md) | Render architecture, costs, variables and provisioning order |
| [Production operations](docs/32_PRODUCTION_OPERATIONS.md) | Monitoring, restart, rollback and expiry limitations |
| [Phase 6 manual QA](docs/qa/PHASE_06_MANUAL_QA.md) | Exactly 30 owner-operated production checks, initially NOT TESTED |
| [Phase 6 report](docs/PHASE_06_REPORT.md) | Prompt 9 authorization checkpoint and I01–I25 status |

The demo uses fictional companies and records. Its supported actions change synthetic internal case state. Payments, supplier contact, and live procurement integrations are outside scope. A single application instance is the initial operating assumption.

## Quick start on Windows

Prerequisites are Python 3.12, uv, Docker Desktop, and PowerShell. Keep real values only in the ignored `.env` file.

```powershell
uv sync --all-groups
docker compose up -d --wait
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8001 --workers 1
Set-Location frontend
npm ci --ignore-scripts
npm run dev
```

Open the QA interface at `http://localhost:5173`. Backend health is
`http://127.0.0.1:8001/health` and API documentation is at
`http://127.0.0.1:8001/docs`. A browser session starts with `POST /api/v1/sessions`; that endpoint
creates an isolated copy of all eight scenarios and sets an HttpOnly cookie.

The verified provider is `gemini-3.5-flash-lite` through `google-genai==3.9.0`. Prompt 4's live
artifact records four real native-tool investigations, real MCP calls, provider usage and measured
latency without storing the API key.

The business calculations remain deterministic and read-only while the model chooses which
evidence to retrieve. Run an authorized internal investigation—not a public endpoint—with:

```powershell
$env:PYTHONPATH="backend"
uv run python scripts/run_investigation.py --case RO-01
```

The live artifact can be regenerated from explicitly selected run IDs with
`scripts/export_live_agent_evidence.py`. The earlier deterministic artifact remains separate and
is labeled as non-agent evidence.

## Verification commands

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check backend tests scripts
.\.venv\Scripts\ruff.exe format --check backend tests scripts
uv run pip-audit
Set-Location frontend
npm run test -- --run
npm run typecheck
npm run lint
npm run format:check
npm run build
npm audit --audit-level=high
```

See the [local development guide](docs/13_LOCAL_DEVELOPMENT_GUIDE.md) before resetting any database. No reset command runs automatically.
