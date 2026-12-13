# ADR-002: Agent, evidence and security boundaries

Status: Accepted
Date: 13 December 2026

## Context

The model must genuinely choose tools while financial claims, evidence access and business authority
remain deterministic. Retrieved supplier content can be malicious, and the model/provider are
outside the trusted transaction boundary.

## Decisions

### LangGraph orchestration

- **Chosen approach:** One typed `StateGraph` for model, tool and finalization transitions.
- **Alternatives considered:** A hand-written loop; a broad provider-agent framework.
- **Benefits:** Explicit conditional edges, bounded state and testable failure/repair paths while the
  model retains tool choice.
- **Trade-offs:** LangGraph adds a dependency and state vocabulary. Persistence still belongs to the
  application, not an implicit graph checkpoint.

### Gemini provider

- **Chosen approach:** Google Gen AI SDK with Gemini native function calling and constrained output.
- **Alternatives considered:** OpenAI adapter; provider-agnostic orchestration middleware.
- **Benefits:** Verified real tool calling, usage metadata and structured-output support with a narrow
  adapter.
- **Trade-offs:** Availability, quotas, model lifecycle and output quality are external. The design
  retains a provider boundary but only Gemini is currently implemented and verified.

### Official MCP SDK over private stdio

- **Chosen approach:** One official-SDK MCP subprocess per investigation, communicating over stdio.
- **Alternatives considered:** Direct Python tool calls; public HTTP MCP; a long-lived shared MCP
  process.
- **Benefits:** Genuine protocol initialization/discovery, no public MCP port and strong per-run scope
  and cleanup.
- **Trade-offs:** Subprocess startup/teardown overhead and Linux environment-path sensitivity. A
  shared remote MCP service would need independent authentication and tenancy.

### Deterministic financial reconciliation

- **Chosen approach:** Server-side `Decimal` calculations for quantity, price, duplicate and overall
  claims. The model explains results but does not calculate authoritative amounts.
- **Alternatives considered:** Model arithmetic; floating point; accepting any amount present in
  evidence text.
- **Benefits:** Exact, repeatable currency results and prevention of RO-07 double counting.
- **Trade-offs:** Financial rules must be implemented and tested explicitly; this demonstration does
  not cover tax, FX, allocations or complex production tolerances.

### Structured output plus server validators

- **Chosen approach:** Strict Pydantic schema followed by evidence, material coverage, typed finance
  and action validation, with one bounded repair.
- **Alternatives considered:** Free-form text parsing; schema validation alone; unlimited retries.
- **Benefits:** Plausible unsupported answers fail closed, and repair has a deterministic limit.
- **Trade-offs:** Valid model wording can be rejected when it violates the exact contract. More repair
  attempts could consume quota without improving correctness.

### Restricted MCP database identity

- **Chosen approach:** An independently SQL-created `resolveops_mcp_runtime` LOGIN role with
  NOINHERIT, default read-only transactions, no memberships and narrow SELECT grants.
- **Alternatives considered:** Application owner credential; Render-managed rotation identity; only
  application-level read-only checks.
- **Benefits:** A compromised tool subprocess cannot inherit administrator privileges or write
  business rows.
- **Trade-offs:** Role bootstrap, migrations and startup verification add deployment work. The first
  Render-managed credential design was rejected after it inherited administrator access.

### Session-scoped RLS

- **Chosen approach:** Repository filters plus PostgreSQL RLS based on transaction-local
  `app.demo_session_id` for MCP reads.
- **Alternatives considered:** Application filtering alone; separate database/schema per browser.
- **Benefits:** Defense in depth and no rows when scope is absent.
- **Trade-offs:** Policy ownership and role identity must be verified carefully; RLS is not a
  substitute for API authentication.

## Consequences

The model is influential but not authoritative. Tool access, money, findings and actions remain
closed-world. Provider failures can stop an investigation, but cannot bypass the database or action
boundaries.
