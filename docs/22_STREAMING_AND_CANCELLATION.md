# Streaming and cancellation

## Lifecycle and ownership

FastAPI creates an `AgentRun` before scheduling work in the in-process `InvestigationTaskManager`.
The supported lifecycle is:

`QUEUED → RUNNING → AWAITING_APPROVAL → APPROVED → COMPLETED`

Alternate terminal paths are `COMPLETED` (no action proposed), `REJECTED`, `CANCELLED`, `FAILED`,
and `INTERRUPTED`. A stop first persists `CANCEL_REQUESTED`; only backend task termination changes
it to `CANCELLED`. On API startup, runs left queued, running, or cancel-requested are marked
`INTERRUPTED` with a durable event, so abandoned work is never presented as active indefinitely.

The replay endpoint also treats `APPROVED` and `REJECTED` as caught-up terminal stream states.
This prevents a historical decision-state stream from remaining open while preserving the
separate approved-to-executed business transition.

The task registry is process-local. The backend must therefore run with exactly one Uvicorn worker.
Horizontal workers require a durable queue/worker owner and are outside this local phase.

## Server-Sent Events

`GET /api/v1/investigations/{run_id}/events` is a genuine `text/event-stream` endpoint. Events are
written to PostgreSQL before delivery and contain the stable run ID, database event ID, monotonic
sequence, UTC timestamp, type, and bounded sanitized payload. It reports initialization, model
boundaries, requested tools, real MCP results, validation, findings, errors, and terminal status.
Private model reasoning and raw credentials are never events.

Reconnect using either `Last-Event-ID` or the `after` query parameter. The server returns events
in batches of 100 and emits a comment heartbeat after 15 seconds without a new event. The React
reducer de-duplicates by sequence and sorts monotonically. Refreshing the browser reloads the run
and its stored history. Disconnecting EventSource does not cancel server work; only the stop route
does that.

Gemini's current adapter uses complete `generate_content` turns. Progress is incremental at real
model/tool/MCP boundaries, not provider token chunks. No artificial typing delays are used and the
interface does not claim token-level streaming.

## Cancellation boundary

`POST /api/v1/investigations/{run_id}/cancellation` requires the signed demo-session cookie, the mutation
guard header, and an allowed Origin when supplied. It persists intent before cancelling the owned
async task. The agent checks cancellation before model scheduling, around provider completion,
between tool calls, and before finalization. Task cancellation closes the provider and the scoped
MCP context manager. A final `run.cancelled` event is stored only after backend termination.

Pending proposals are invalidated when cancellation is accepted. The approval and execution
services also reject cancelled runs, so a late result cannot authorize a write. A transaction that
committed before a later stop request remains committed; cancellation is not represented as an
undo mechanism. Provider infrastructure may still bill work already accepted before cancellation.

## Local routes

| Method and route                                    | Purpose                        |
| --------------------------------------------------- | ------------------------------ |
| `POST /api/v1/cases/{case_id}/investigations`       | Create one active attempt      |
| `GET /api/v1/cases/{case_id}/investigations`        | Persistent attempt history     |
| `GET /api/v1/investigations/{run_id}`               | Current run, metrics, proposal |
| `GET /api/v1/investigations/{run_id}/events`        | SSE replay and live tail       |
| `POST /api/v1/investigations/{run_id}/cancellation` | Request server cancellation    |
| `GET /api/v1/investigations/{run_id}/findings`      | Validated findings only        |
