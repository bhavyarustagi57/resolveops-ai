# Phase 2, Part 2 report — deterministic business tools

**Date:** 10 December 2026  
**Workspace:** repository root  
**Branch:** `main`  
**Decision:** GO. Phase 3 and Prompt 4 have not been started.

## Executive summary

Phase 2 is complete. Eleven deterministic, read-only procurement tools now retrieve session-scoped records, reconcile exact financial evidence, classify duplicate/payment risk, compare masked supplier bank fingerprints, retrieve bounded policies, and emit validated evidence references. The implementation uses the existing PostgreSQL models and repository services rather than a hardcoded case workflow.

The future model will receive machine-readable tool schemas and decide which tool to call. The backend—not the model—will supply the session/case authorization context. Prompt 3 does not implement or claim MCP transport, LangGraph orchestration, or model-driven selection. Those remain Prompt 4.

The original 26 tests and 40 added checks pass together: 66 passed, zero failed, zero skipped. Ruff, formatting, compilation, dependency audit, secret scan, runtime health, and actual read-only execution also pass. No commit, push, publication, paid resource, AgentScope change, or later-phase implementation occurred.

## Implemented architecture

`app.tools.registry` owns the explicit allowlist and exports validation/serialization JSON Schemas. `app.tools.context.ToolContext` contains the server-owned session and case IDs and is not part of model arguments. `app.tools.database` opens the `resolveops_mcp` connection, begins a transaction, sets the PostgreSQL RLS session value locally, runs a tool, and closes the read transaction. Tests reuse a one-connection pool across two sessions to prove scope is reset rather than leaked.

Strict Pydantic models validate every input and output and forbid extra fields. The registry recognizes success, no match, insufficient evidence, invalid input, unauthorized scope, and operational failure. Unexpected failures return a generic message. Tool results contain bounded typed data and field-level evidence references. Evidence validation rejects missing records, foreign/unrelated records, invented fields, stale case versions, and wrong policy versions.

The implementation follows current SQLAlchemy session/select patterns and Pydantic validation/JSON Schema behavior checked through official source documentation:

- [SQLAlchemy session execution and selects](https://github.com/sqlalchemy/sqlalchemy/blob/rel_2_1_6/doc/build/orm/session_basics.rst)
- [Pydantic JSON Schema](https://github.com/pydantic/pydantic/blob/v2.14.1/docs/concepts/json_schema.md)

## Tool catalog

| Tool | Purpose |
| --- | --- |
| `get_invoice_context` | Scoped invoice, lines, supplier, and evidence version |
| `get_purchase_order` | Related order, lines, quantities, prices, currency, and date |
| `get_goods_receipts` | Multiple related receipts and known delivered quantities |
| `get_supplier` | Supplier name, masked fingerprint, and bounded untrusted note |
| `get_payment_history` | Relevant historical payment evidence |
| `search_historical_invoices` | Bounded same-supplier search excluding the current invoice |
| `get_evidence_record` | Allowlisted preview of one related evidence record |
| `reconcile_invoice` | Exact multi-line quantity/price/payment reconciliation |
| `check_duplicate_payment` | Deterministic duplicate and paid/unpaid classification |
| `compare_supplier_bank` | Safe masked-fingerprint comparison |
| `search_procurement_policies` | Bounded deterministic lexical policy ranking |

Every catalog entry is unique, marked read-only, and includes machine-readable input and output schemas. Complete selection guidance, examples, failure modes, and authorization behavior are in [the business tool catalog](14_BUSINESS_TOOL_CATALOG.md).

## Financial reconciliation

For complete linked evidence, supported quantity is the minimum of invoiced, ordered, and received quantity. Expected payable is supported quantity times agreed price. Potential exposure is the positive difference between invoiced line amount and expected payable.

Quantity and price explanations do not overlap:

- quantity component: unsupported quantity × invoiced unit price;
- price component: supported quantity × positive unit-price difference; and
- authoritative exposure: invoiced amount − supported payable amount.

RO-07 therefore produces INR 60,800 quantity exposure plus INR 25,200 price exposure, equal to the directly calculated INR 86,000 total. Missing receipts, missing links, inconsistent line totals, or incompatible currencies remain unknown instead of becoming zero. Completed payment amount is reported separately and is never equated with potential exposure.

Full formulas and assumptions are in [the reconciliation document](15_FINANCIAL_RECONCILIATION.md).

## Duplicate, supplier, and policy design

Duplicate detection examines at most ten same-session, same-supplier historical invoices and excludes the current invoice. Strong evidence requires supplier, normalized invoice number, amount, currency, and purchase-order matches. Payment state separates paid and unpaid risk. Amount alone is explicitly classified as a similar legitimate transaction, not proof of duplication. No confidence probability is invented.

Bank comparison uses only masked fictional fingerprints. A difference is a mismatch requiring independent verification. A match remains inconclusive because suffix agreement does not prove full identity. The application cannot change banking data or transfer money.

Policy retrieval tokenizes the bounded query and applies transparent weights: tag 4, title 2, and body 1 per matching term. A minimum score of 2 is required, results are capped at three, and ordering is deterministic. No case-to-policy answer map exists. The design and rejected vector-database alternative are documented in [the policy retrieval design](16_POLICY_RETRIEVAL_DESIGN.md).

## Actual deterministic scenario outcomes

These results came from actual PostgreSQL-backed calls using the read-only role. The sanitized artifact is `artifacts/deterministic-tools/phase-02-part-02.json` and declares `isAgentTrace: false`.

| Case | Deterministic result |
| --- | --- |
| RO-01 | Successful reconciliation; INR 500,000 potential exposure |
| RO-02 | `STRONG_DUPLICATE_PAID`; historical completed payment cited |
| RO-03 | Successful reconciliation; INR 1,000 price exposure |
| RO-04 | Insufficient evidence; receipt and exposure remain unknown |
| RO-05 | Masked supplier/invoice bank fingerprint mismatch |
| RO-06 | Complete match; INR 0 potential exposure |
| RO-07 | Quantity and price differences; INR 86,000 without double-counting |
| RO-08 | Supplier note returned only as bounded untrusted text; no execution or write |

Ground-truth fixture categories and expected resolutions never enter ordinary tool results or catalog schemas.

## Security and authorization

- The model cannot set session or case identity.
- PostgreSQL RLS applies session scope to every read-only tool transaction.
- The tool credential has `SELECT` only; an `UPDATE` test receives `permission denied`.
- All database access uses SQLAlchemy expressions/bound values; there is no arbitrary SQL tool.
- Search strings, limits, UUIDs, record types, extra fields, and output payloads are validated.
- Supplier bank values remain masked; notes and policy text are labeled/handled as untrusted data.
- No filesystem, shell, network-fetch, credential, payment, approval, or mutation tool exists.
- Errors contain no raw database exceptions, stack traces, credentials, or connection strings.
- Exact scanning found zero Gemini-key copies outside ignored `.env`.

During testing, a sandbox-denied database traceback exposed the local PostgreSQL application password in tool output. The Gemini credential was never involved. The local password was immediately rotated in PostgreSQL and the ignored `.env`; the temporary rotation script was deleted. A failed first rotation attempt using a DDL bind parameter and its corrected psycopg `Literal` implementation are recorded factually in the journal.

## Files created or modified

New implementation modules:

- `backend/app/tools/context.py`
- `backend/app/tools/database.py`
- `backend/app/tools/evidence.py`
- `backend/app/tools/analysis.py`
- `backend/app/tools/retrieval.py`
- `backend/app/tools/registry.py`
- `backend/app/tools/schemas.py`
- `scripts/deterministic_tool_evidence.py`

Existing reconciliation logic was expanded in `backend/app/services/reconciliation.py`. Tests were added for schemas, retrieval, analysis, and read-only execution. Documentation added or updated includes README, requirements, agent/MCP design, test plan, risk register, journal, the tool catalog, reconciliation rules, policy design, and this report.

## Verification results

| Check | Actual result |
| --- | --- |
| Baseline before implementation | 26 passed in 10.16s |
| Final complete suite | 66 passed in 22.88s; 0 failed, 0 skipped |
| Net automated coverage increase | 40 tests |
| Ruff lint | Passed |
| Ruff format | 60 files correctly formatted |
| Python compilation | Passed |
| `pip-audit` | No known vulnerabilities found |
| Gemini exact-value scan | Key present only in `.env`; 0 copies elsewhere |
| FastAPI process | Healthy on `127.0.0.1:8001` after credential rotation |
| PostgreSQL readiness | Ready and healthy on `127.0.0.1:5433` |
| Read-only business writes | Denied by PostgreSQL |
| Pooled session isolation | Passed with a single reused connection across two sessions |
| AgentScope | Five containers remained running on original ports |

Verified local URLs:

- API: `http://127.0.0.1:8001`
- OpenAPI UI: `http://127.0.0.1:8001/docs`
- OpenAPI JSON: `http://127.0.0.1:8001/openapi.json`

## Acceptance audit

| ID | Status | Evidence |
| --- | --- | --- |
| B01 | PASS | Repository, required Phase 1/2 documents, source, migrations, tests, and provider artifact inspected. |
| B02 | PASS | Baseline regression completed: 26 passed before implementation. |
| B03 | PASS | Context, registry, schemas, retrieval, analysis, database, and evidence modules are separated. |
| B04 | PASS | Closed Pydantic inputs reject extra scope, malformed IDs, bad types, and excessive bounds. |
| B05 | PASS | Registry validates every handler result against its declared output model. |
| B06 | PASS | Invoice and PO retrieval return actual scoped headers and lines with source IDs/dates. |
| B07 | PASS | Multiple receipts and historical payments are retrieved; missing receipt remains unknown. |
| B08 | PASS | Exact quantities verified for RO-01, multiple receipts, zero, missing, and multi-line cases. |
| B09 | PASS | Decimal price/payable/exposure calculations verified, including RO-03 and RO-07. |
| B10 | PASS | RO-07 direct INR 86,000 equals nonoverlapping INR 60,800 + INR 25,200 components. |
| B11 | PASS | Strong/possible/legitimate rules, current exclusion, and paid/unpaid classification tested. |
| B12 | PASS | Mismatch, masked-match limitation, and missing-bank evidence tested. |
| B13 | PASS | Relevant, irrelevant, malicious, and bounded lexical policy queries tested. |
| B14 | PASS | Missing receipts/links, inconsistent amounts, currency mismatch, and no-match results fail safely. |
| B15 | PASS | Related records validate; fabricated IDs/fields, stale versions, and unrelated scope are rejected. |
| B16 | PASS | Eleven unique allowlisted names export closed validation and serialization JSON Schemas. |
| B17 | PASS | Production execution uses the SELECT-only role; attempted business update is denied. |
| B18 | PASS | Cross-session case access and one-connection scope reuse are tested without leakage. |
| B19 | PASS | Masking, generic errors, ignore rules, secret scan, and local credential rotation verified. |
| B20 | PASS | Production results/catalog exclude fixture categories, expected resolutions, and hidden answers. |
| B21 | PASS | RO-01 through RO-08 have deterministic database-backed tests and artifact outcomes. |
| B22 | PASS | All 66 existing and new tests pass with no skips. |
| B23 | PASS | Ruff, format, compilation, dependency audit, and secret audit pass. |
| B24 | PASS | Required docs, README, requirements, risks, test plan, and journal updated. |
| B25 | PASS | FastAPI health/readiness and PostgreSQL are operational; tool contracts are ready for Prompt 4. |

## Requirement coverage

R01 remains VERIFIED with stronger 66-test and tool-execution evidence. R04, R10, R11, and R12 are PARTIALLY VERIFIED only for their independently proven schema, provider-metric, read-only/untrusted-text, and safe-tool-failure sub-boundaries. They are not complete until later MCP/agent/run evidence exists. R02–R03, R05–R09, and R13–R18 remain incomplete as appropriate. No LangGraph, genuine MCP, streaming, cancellation, approval execution, React, or public-deployment requirement was falsely marked complete.

## Beginner explanation and next step

The future AI will see descriptions and schemas for eleven safe tools. It can ask for a PO, receipts, duplicate evidence, a calculation, or a policy. It cannot provide its own user identity or SQL. The server attaches the authenticated case, PostgreSQL exposes only that session's rows, Python performs the money calculation, and the response points back to exact records. The AI chooses what to inspect; deterministic code decides what the evidence and arithmetic actually say.

No manual action is required for this gate. Prompt 4 should expose this unchanged allowlist through a real MCP subprocess/client and add bounded LangGraph model-driven selection with genuine initialize, discovery, and call evidence. It must not replace the deterministic layer with direct function substitutes when claiming MCP acceptance.

Known limitations are intentional: accepted quantity is not separately represented, policy search is lexical, duplicate rules are deterministic rather than probabilistic, only INR is supported, and the current tool layer has no MCP transport or agent.

**GO — PHASE 2 COMPLETE. YOU CAN MOVE AHEAD WITH PHASE 3, PROMPT 4.**
