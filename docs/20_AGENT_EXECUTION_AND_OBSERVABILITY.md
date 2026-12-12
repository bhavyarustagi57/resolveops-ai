# Agent execution and observability

Each run has a UUID and ordered, schema-versioned events. `DatabaseEventSink` persists events while
the run executes, so Prompt 5 can replay and stream the same interface rather than inventing a new
event model.

Implemented event types include:

- `run.initialized` and `run.terminal`;
- `model.call.started`, `model.call.completed`, and `model.call.failed`;
- `tool.call.requested`, `mcp.call.completed`, and `mcp.call.failed`;
- `output.validation.failed`; and
- `findings.validated`.

Events contain factual operation names, sanitized model arguments, statuses, actual measured
latency, provider-reported token fields when available, counters, and error categories. They do
not contain chain-of-thought, raw prompts, provider keys, database URLs, passwords, authorization
headers, or environment dumps.

`agent_runs` stores the model ID, terminal status, model/tool counts, reported tokens, accumulated
model/tool latency, and terminal reason. `tool_executions` stores ordered tool name, status,
duration, schema version, and a bounded status summary. Validated findings and eligible inert
proposals use the existing session-scoped tables.

On-call questions this evidence answers are:

1. Which model and tools ran for a specific case?
2. Did a run stop because of validation, provider/MCP failure, timeout, or a budget?
3. What latency and provider-reported usage did each model call contribute?
4. Which retrieved records support the final finding and proposal?

The sanitized live artifact is
`artifacts/live-agent/phase-03-part-01.json`. It records real provider executions separately from
controlled automated tests.
