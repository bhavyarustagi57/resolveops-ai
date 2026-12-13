# ADR-003: Interaction, delivery, reliability and evaluation

Status: Accepted
Date: 13 December 2026

## Context

Reviewers need incremental factual progress, safe actions, bounded public resource use, a low-cost
deployment and reproducible evaluation without consuming provider quota.

## Decisions

### SSE rather than WebSockets

- **Chosen approach:** PostgreSQL-backed Server-Sent Events for one-way lifecycle progress; commands
  remain ordinary HTTP requests.
- **Alternatives considered:** WebSockets; polling; simulated token streaming.
- **Benefits:** Browser-native reconnect, numbered replay and a simpler one-way protocol matching the
  actual model/tool events.
- **Trade-offs:** No bidirectional channel or provider token streaming. Connections are time-bounded
  and reconnect after interruption.

### Human decision separated from execution

- **Chosen approach:** The reviewer first approves/rejects the digest-bound proposal, then explicitly
  requests execution.
- **Alternatives considered:** Execute on approval; model-triggered execution; frontend-only guard.
- **Benefits:** A lost approval response cannot ambiguously replay a mutation, and execution can
  revalidate expiry, evidence version, cancellation and idempotency.
- **Trade-offs:** Two user steps and additional proposal state. Approval alone intentionally changes
  no procurement record.

### Docker and Render deployment

- **Chosen approach:** Multi-stage Docker image on one Render web service with same-region managed
  PostgreSQL.
- **Alternatives considered:** Separate static frontend/API; Kubernetes; another managed host.
- **Benefits:** One public origin, reproducible build and low operational cost for the assignment.
- **Trade-offs:** Free cold starts, ephemeral web filesystem, database limits/expiry and exactly one
  application worker for task ownership.

### Budgets, retries and cancellation

- **Chosen approach:** Explicit model/tool/token/context/result/time budgets, three provider attempts
  only for retryable 5xx responses, one output repair and server-confirmed cancellation.
- **Alternatives considered:** SDK default retries; unlimited repair; browser-only cancellation.
- **Benefits:** Bounded quota use, factual metrics and no duplicated tools or mutations.
- **Trade-offs:** A transient failure after the budget is exhausted terminates safely. In-flight
  provider work may already consume quota, and unknown usage remains partial.

### Deterministic mock-provider evaluation

- **Chosen approach:** Versioned eight-scenario fixtures run through the production agent and
  validators with scripted provider/MCP boundaries and plausible negative outputs.
- **Alternatives considered:** Live-only benchmarks; validator unit tests alone; model-graded output.
- **Benefits:** Repeatable, free, offline correctness and safe-rejection metrics with exact
  denominators.
- **Trade-offs:** It measures contract enforcement, not Gemini accuracy, availability or production
  latency. Live and owner evidence must remain separate.

## Consequences

The demonstration is reproducible and bounded but not horizontally scalable or independent of
Render/Gemini availability. Documentation must distinguish deterministic evaluation from observed
live behavior and retain partial production checks.
