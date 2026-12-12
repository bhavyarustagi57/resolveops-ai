# Phase 4 frontend architecture

## Boundary

The React/TypeScript application remains a presentation and interaction layer. FastAPI and
PostgreSQL remain authoritative for session scope, evidence, findings, Decimal calculations,
proposal digests, expiry enforcement, human decisions, mutations and audit history. The frontend
does not simulate tools, calculate authoritative exposure, approve actions or reconstruct payloads.

## Component structure

```text
App
├── application shell and URL navigation
├── Overview
│   ├── backend dashboard metrics
│   ├── status/risk summaries
│   ├── CaseQueue preview
│   └── recent investigations and audit activity
├── CaseQueue
│   └── bounded search and status filtering
├── investigation workspace
│   ├── MetricsStrip
│   ├── Records
│   ├── Results / evidence disclosures
│   ├── Timeline / technical disclosures
│   ├── ApprovalPanel / ConfirmDialog
│   └── InvestigationHistory
└── AuditHistory
```

`useWorkspace` owns session bootstrapping, API reads, selected case/run, SSE lifecycle, mutation
state and safe error categories. Formatting, navigation and event de-duplication remain pure
utilities with deterministic tests.

## Data sources

| Surface | Authoritative source |
| --- | --- |
| Dashboard counts and potential reconciliation exposure | `GET /api/v1/dashboard` |
| Queue and business labels | `GET /api/v1/cases` |
| Invoice, PO, receipts, payments and supplier | Existing case record endpoints |
| Run state, findings and proposal | Investigation list/detail endpoints |
| Historical and live activity | Existing persisted SSE replay endpoint |
| Decisions and executions | Existing guarded proposal mutation endpoints |
| Audit history | Existing case audit endpoint |

The demo has eight bounded cases. The overview/history views load their per-case investigation and
audit records once after session bootstrapping; there is no polling loop. Active runs use one
EventSource. Selecting a terminal attempt opens the same endpoint from sequence zero, receives the
persisted replay and closes on the terminal event. The reducer de-duplicates by sequence.

Session verification reuses the successful dashboard response instead of issuing a duplicate
request. Case selection carries a monotonic request generation; late case, history or audit
responses are discarded when the user has moved elsewhere. EventSource timers and subscriptions
are closed on run change and unmount. Terminal refresh uses one authoritative history read rather
than an additional run-detail request.

## Navigation and selection

`navigation.ts` owns four views: overview, queue, investigations and audit. The URL stores only the
view, case UUID and run UUID. These are scoped resource identifiers, not authorization. Session
tokens remain in the HttpOnly cookie and no credential is placed in a URL or persistent browser
storage. Back/forward navigation is handled through `popstate`.

Known identifiers are mapped to business references in prose. Full identifiers remain available
only as technical titles or shortened attempt references. Persisted model text is not rewritten in
storage; presentation replaces a known current case UUID with its `RO-xx` reference.

## Errors and controlled actions

Errors are typed as session, load, investigation, decision or execution failures. Session expiry
clears prior session-owned records and offers an explicit new-demo-session recovery. Investigation
retry remains a distinct case action. A rejected or expired approval never starts another
investigation automatically.

Approval, rejection and execution use confirmation dialogs but submit the exact server-returned
proposal ID and digest. Approval and execution are separate controls. The UI calculates a local
expiry display to remove inappropriate controls; the backend still performs authoritative expiry
validation.

Consequential requests are never silently replayed. A network or response ambiguity triggers
read-only reconciliation of records, run history and audit state. A synchronous mutation lock
also prevents duplicate start/decision/execution gestures. Confirmation dialogs name the exact
action, trap keyboard focus, close on Escape and restore the initiating control.

## Cancellation metrics correction

Cancellation could interrupt LangGraph before its accumulated state returned, causing finalization
to persist zeros despite durable completed events. `DatabaseEventSink` now reconstructs only
observed model/tool boundaries, completed latency and known reported usage from the run's stored
events when terminal state is `CANCELLED`. An unfinished model request marks usage incomplete.
Historical rows are not rewritten; the change applies to future cancellations.

## Security and performance

- API requests retain same-origin credentials and the established CSRF header.
- Event payloads are rendered as text; unrestricted raw provider responses are not exposed.
- Technical details show allowlisted factual fields rather than arbitrary payload dumps.
- EventSource cleanup occurs on case/run change and component unmount.
- Business-record interfaces mirror the FastAPI response schemas, including payment details and
  pagination metadata; `Record<string, unknown>` is retained only for genuinely open payloads.
- No new runtime dependency, analytics, account model or production integration was introduced.
- The existing CSP remains unchanged.
