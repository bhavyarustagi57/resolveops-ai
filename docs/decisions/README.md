# Architecture decision records

These records explain the current ResolveOps AI design. They are retrospective documentation of
implemented choices, not claims that every alternative was benchmarked.

| ADR                                                   | Scope                                                                                  | Status   |
| ----------------------------------------------------- | -------------------------------------------------------------------------------------- | -------- |
| [ADR-001](001-platform-and-data-stack.md)             | FastAPI, React/TypeScript, PostgreSQL, SQLAlchemy and Alembic                          | Accepted |
| [ADR-002](002-agent-evidence-and-security.md)         | LangGraph, Gemini, MCP, deterministic finance, validation, restricted identity and RLS | Accepted |
| [ADR-003](003-interaction-delivery-and-evaluation.md) | SSE, approval/execution, Docker/Render, budgets/cancellation and offline evaluation    | Accepted |

When a decision changes, add a new ADR that supersedes the relevant record; do not rewrite the old
reasoning as if the earlier choice never existed.
