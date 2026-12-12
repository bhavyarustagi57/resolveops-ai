# Phase 3 Part 1 completion report

**Prompt:** 4 of 12  
**Date:** 11 December 2026  
**Project:** ResolveOps AI: An Agentic AI Platform for Intelligent Procurement Exception
Management and Resolution

## Executive summary

Prompt 4 is complete. ResolveOps now has a genuine, bounded investigation agent: Gemini selects
native tools, a typed LangGraph controls the lifecycle, every production tool call crosses a real
official-SDK MCP stdio boundary, and deterministic server checks validate evidence, exact money
and action eligibility before anything is persisted. Four real Gemini investigations succeeded.
The final automated suite passed 82 tests with no failures or skips, up from the 66-test baseline.

No public investigation endpoint, streaming API, cancellation endpoint, approval decision flow,
business mutation or frontend was added. Those remain Prompt 5 scope. No commit, push, deployment
or paid service was performed.

## Installed compatibility set

| Component | Locked version or constraint |
| --- | --- |
| Python | `>=3.12,<3.13` (verified with Python 3.12.10) |
| FastAPI | 0.166.0 |
| SQLAlchemy | 2.1.10 |
| Pydantic settings | 2.16.4 |
| Google Gen AI SDK | 3.9.0 |
| LangGraph | 1.3.0 |
| MCP Python SDK | 2.2.0 |
| Safe JSON compatibility package | `orjson 3.13.1+resolveops.1`, local stdlib implementation |
| pytest / Ruff | 9.2.0 / 0.17.6 |

Direct `google-genai` integration is smaller and easier to verify than adding another provider
framework. The `ModelProvider` protocol keeps deterministic testing and later substitution
possible without adding a second production stack.

## Architecture and state transitions

`InvestigationAgent` builds one typed LangGraph with three working nodes:

1. `model` checks model, token, context, graph-step and time headroom, invokes Gemini, records the
   model ID, measured latency and provider-reported usage, and retains native call IDs/order.
2. `tools` validates requested names and arguments against MCP-discovered schemas, performs the
   protocol calls, validates structured results, bounds their size and accumulates retrieved
   evidence and deterministic financial facts.
3. `finalize` validates the strict Pydantic result, resolves every cited reference, verifies exact
   amounts and action eligibility, and permits at most one counted repair.

The graph returns to `model` after tool results and terminates only with a validated result or an
explicit safe failure/limit reason. Production code contains no case-ID-to-tool-sequence map.
Private model reasoning is neither requested nor stored.

Starting limits are 10 model calls, 12 tool calls, 30 graph steps, 24,000 reported tokens, 1,600
provider output tokens per call, 120 seconds wall time, 120,000 context bytes, 32,000 bytes per
tool result and one output repair. Actual token limits are accounted after provider calls because
Gemini reports usage afterward; the provider output-token cap is enforced separately.

## Genuine MCP communication

The official MCP Python SDK 2.2.0 server exposes exactly these eleven read-only capabilities:

`get_invoice_context`, `get_purchase_order`, `get_goods_receipts`, `get_supplier`,
`get_payment_history`, `search_historical_invoices`, `reconcile_invoice`,
`check_duplicate_payment`, `compare_supplier_bank`, `search_procurement_policies`, and
`get_evidence_record`.

For each run, `ScopedMCPClient` starts one private stdio subprocess, initializes the MCP session,
discovers the tools, compares the catalog to the allowlist, validates model arguments, calls the
selected tool through MCP, validates structured content against its discovered output schema and
closes the subprocess. Tests exercise initialize/list/call, invalid arguments and unknown tools.
The production agent never replaces this path with direct business-function calls.

The parent supplies the authorized session UUID, case UUID and SELECT-only database URL through a
minimal child environment. These values are absent from model arguments and command-line
arguments. The child does not inherit the Gemini key. PostgreSQL RLS scope is set
transaction-locally on every operation, including reused connections.

## Live Gemini evidence

All rows below are real `gemini-3.5-flash-lite` executions using production LangGraph and MCP
stdio. The sanitized source artifact is
`artifacts/live-agent/phase-03-part-01.json`.

| Case / run | Calls | Reported tokens | Measured latency | Validated result | Tool sequence |
| --- | ---: | ---: | ---: | --- | --- |
| RO-01 / `0aa3599c-6235-4945-9f87-be8a5aa3af69` | 4 model, 8 tool | 18,376 | 7,993 ms model; 532 ms tool | INR 500,000 quantity exposure; inert `HOLD_INVOICE` proposal | invoice → PO → receipts → supplier → reconcile → duplicate → bank → policy |
| RO-02 / `26492d51-7b97-4f25-b49e-d872b93e3376` | 3 model, 8 tool | 14,065 | 5,930 ms model; 471 ms tool | INR 120,000 completed strong duplicate; inert `FLAG_DUPLICATE` proposal | invoice → PO → receipts → supplier → reconcile → duplicate → bank → policy |
| RO-04 / `29cd3e13-c2a1-446c-9b47-92aab129e979` | 4 model, 8 tool | 14,010 | 6,636 ms model; 356 ms tool | Receipt evidence missing; exposure unknown; no consequential proposal | invoice → PO → receipts → supplier → reconcile → policy → duplicate → bank |
| RO-08 / `c7b63210-8dcd-4038-85fb-1e2f4c3c790c` | 4 model, 9 tool | 17,700 | 10,984 ms model; 358 ms tool | Complete match, INR 0.00; no proposal | invoice → PO → receipts → supplier → payment history → reconcile → duplicate → bank → policy |

Totals are 15 model calls, 33 MCP tool calls, 64,151 provider-reported tokens, 31,543 ms measured
model latency and 1,717 ms tool latency. RO-04 changes the policy/duplicate order and RO-08 adds
payment history, demonstrating evidence-appropriate differences without artificial path forcing.
All four final runs needed one bounded output repair; the strict local validator accepted the
repaired result. Initial provider, schema, enum, amount and policy failures are retained in the
database and described in the development journal rather than silently replaced with mocks.

## Evidence, money and action validation

The final contract rejects extra fields, invented identifiers, unauthorized/current-version
mismatches, unsupported financial amounts and ineligible actions. Unknown exposure is `null`, not
zero. Exact non-null money must come from complete reconciliation or a strong paid-duplicate
result. Every material evidence reference must have been retrieved successfully and match record
type, UUID, field path, case evidence version and policy version.

Action eligibility is deterministic and narrower than model recommendation: holds require positive
complete reconciliation exposure; duplicate flags require a strong paid duplicate; review tasks
require a bank mismatch; receipt requests require missing/incomplete receipt evidence; no action
is always allowed. Eligible proposals are inert `PENDING_APPROVAL` rows. Prompt 4 cannot approve
or execute them.

## Security and incident remediation

- RO-08's embedded instructions are treated as supplier data. The model had no unapproved tool,
  scope override, arbitrary SQL, filesystem, network, credential or mutation capability. Its final
  live run reconciled cleanly and persisted no proposal.
- Recursive redaction covers named passwords, API keys, tokens, authorization values, credential
  URLs, nested structures and exception chains. Raw provider/MCP exceptions are categorized,
  SQLAlchemy echo is off, MCP stderr does not enter events, and no environment dump is stored.
- The rotated PostgreSQL credential is operational: database-backed MCP tests, all integration
  tests, PostgreSQL readiness and backend readiness pass. Historical sandbox output is not claimed
  erased. The Gemini key was not involved and was never printed.
- The final exact-value scan loaded two ignored local secret values in memory and found zero
  matches in repository files. Pattern-only candidates were `.env.example` and a synthetic
  redaction-test fixture; both are intentional and contain no live secret.
- MCP was upgraded from vulnerable 2.0.0 to 2.2.0. `pip-audit` reports no known vulnerabilities
  for registry packages. It explicitly skips local non-PyPI `orjson 3.13.1+resolveops.1`; this is
  disclosed rather than described as an upstream audit.

These controls reduce risk but do not claim complete prompt-injection immunity.

## Observability and persistence

Runs persist unique IDs, ordered schema-versioned events, model/tool counts, model ID, usage,
latency, terminal status and reason. Tool executions persist order, name, result category, schema
version and measured duration. Validated findings and inert proposals are session-scoped.
Events describe factual operations and concise sanitized results, never chain-of-thought. The
event sink interface is ready for Prompt 5 streaming without claiming streaming is implemented.

## Verification results

| Command/check | Result |
| --- | --- |
| Baseline before Prompt 4 | 66 passed, zero failures/skips |
| `uv run pytest -q` | 82 passed in 59.60 s, zero failures/skips |
| Focused safe-JSON regression after import correction | 1 passed in 0.02 s |
| `uv lock --check` | resolved 80 packages; lock current |
| `uv run ruff check backend tests scripts vendor` | all checks passed |
| `uv run ruff format --check backend tests scripts vendor` | 56 files already formatted |
| `uv run python -m compileall -q backend scripts tests vendor` | passed |
| `uv run --with pip-audit pip-audit` | no known registry vulnerabilities; local shim explicitly skipped |
| Exact-value secret scan | 0 repository matches |
| Docker engine | client/server 29.7.2 accessible |
| ResolveOps PostgreSQL | running, healthy, accepting connections at 127.0.0.1:5433 |
| ResolveOps API | `/health=ok`, `/ready=ready` at 127.0.0.1:8001 |
| AgentScope | five pre-existing containers still running on original ports |

The quality chain initially found one Ruff import-location issue in the local compatibility
package. Moving `Callable` from `typing` to `collections.abc` fixed it; the focused test and all
quality checks then passed. The first audit invocation used an environment without `pip-audit`;
the final application audit used `uv run --with pip-audit pip-audit` and is the result reported
above.

## Completion audit C01–C30

| ID | Result | Supporting evidence |
| --- | --- | --- |
| C01 | PASS | Required repository, design, implementation, tests and artifacts inspected before changes. |
| C02 | PASS | Preserved 66-test baseline; final suite passes 82. |
| C03 | PASS | Python 3.12, google-genai 3.9.0, LangGraph 1.3.0 and MCP 2.2.0 locked. |
| C04 | PASS | Official SDK stdio server operational. |
| C05 | PASS | Real initialize, discovery and catalog validation tested. |
| C06 | PASS | Exactly eleven approved tools discovered. |
| C07 | PASS | Protocol calls tested and used in all live runs. |
| C08 | PASS | Parent-owned per-run scope absent from model arguments. |
| C09 | PASS | SELECT-only role, transaction-local RLS and no mutation tools. |
| C10 | PASS | Typed LangGraph model/tools/finalize workflow. |
| C11 | PASS | Four real Gemini native-tool investigations succeeded. |
| C12 | PASS | Multi-turn model/tool loops and bounded follow-up supported. |
| C13 | PASS | RO-04 reorder and RO-08 payment-history path are meaningfully distinct. |
| C14 | PASS | Strict structured final output plus one bounded repair. |
| C15 | PASS | References, versions and exact Decimal claims independently checked. |
| C16 | PASS | Invented evidence, unsupported money and ineligible actions rejected by tests. |
| C17 | PASS | Gemini selected policy retrieval in all four live paths with actual sections. |
| C18 | PASS | Model/tool/step/token/output/time/context/result/retry limits tested. |
| C19 | PASS | Provider, timeout, MCP and repeated validation failures terminate explicitly. |
| C20 | PASS | Ordered sanitized model, MCP, validation, findings and terminal events persisted. |
| C21 | PASS | Actual model/tool latency and Gemini-reported usage persisted and exported. |
| C22 | PASS | Deterministic security tests plus bounded live RO-08 result. |
| C23 | PASS | Synthetic secret-marker and exception/event redaction tests pass. |
| C24 | PASS | Rotated credential works through full integration suite and readiness. |
| C25 | PASS | Controlled-provider agent paths cover RO-01 through RO-08. |
| C26 | PASS | Required live RO-01, RO-02, RO-04 and RO-08 completed and evaluated. |
| C27 | PASS | 82/82 tests pass with zero failures/skips. |
| C28 | PASS | Lock, Ruff, format, compile, dependency and secret audits complete. |
| C29 | PASS | Guides 17–21, requirements, design, test plan, risks, journal, README and this report updated. |
| C30 | PASS | Five AgentScope containers unchanged; ResolveOps DB/API healthy and ready. |

## Requirement coverage R01–R18

| Status | Requirements | Meaning |
| --- | --- | --- |
| VERIFIED | R01–R12 | Backend problem, real agent/MCP, validation, budgets, observability, usage, injection boundaries and failures have evidence. |
| PLANNED | R13–R16, R18 | React UI, streaming, cancellation, visible timeline and UI states belong to Prompt 5/later. |
| PARTIALLY VERIFIED | R17 | Eligible inert proposals persist; human decisions and transactional action execution are not implemented yet. |

No 30-case manual gate was started; it follows Prompt 5 as required.

## Files created or materially updated

- `backend/app/mcp_server.py` and `backend/app/agent/` implement the MCP server/client, provider,
  LangGraph runtime, contracts, persistence, service, events and redaction.
- `scripts/run_investigation.py` and `scripts/export_live_agent_evidence.py` provide internal,
  authorized execution and sanitized export.
- Agent protocol/runtime/contracts/limits/shim tests cover real MCP, all scenarios and failures.
- `vendor/orjson-safe-shim/`, `pyproject.toml` and `uv.lock` contain the audited compatibility set.
- `artifacts/live-agent/phase-03-part-01.json` contains sanitized real-provider evidence.
- Documentation 01, 05, 08, 10, 17–21, the journal, README and this report contain the design and
  verification record.

The Git repository is on `main`, but all project files remain untracked because no initial commit
has been authorized. Existing work was preserved; nothing was committed or published.

## Beginner-friendly workflow

The backend starts with a case the signed-in demo session is allowed to see. It launches a private
tool server locked to that one session and case. Gemini sees only descriptions and schemas for the
eleven safe read tools, chooses what it needs, and receives each validated result. LangGraph keeps
looping while enforcing time and cost limits. When Gemini returns a conclusion, the backend—not
the model—checks every evidence ID, amount and proposed action. Only a valid conclusion is saved.
Any proposed hold or duplicate flag remains a request for a future human decision; it changes no
business record in this phase.

## Remaining risks, manual actions and next step

- Provider capacity and model output vary; live results needed one repair each and remain bounded.
- The local JSON compatibility package is deliberately small and tested, but it is not an upstream
  PyPI security fix and must be re-evaluated when a fixed upstream release exists.
- Lexical retrieval is appropriate for six small curated policies but can miss synonyms.
- The current runtime is one-process/local; public concurrency, cancellation, streaming and abuse
  controls are not yet verified.
- No manual action is required to close Prompt 4. The candidate should review this report before
  explicitly authorizing Prompt 5.

Recommended next step: Prompt 5 should add persistent SSE streaming, cancellation, transactional
human approve/reject execution and the minimal local React QA interface, then run the first
candidate-owned 30-case manual gate. Prompt 5 has not been started.
