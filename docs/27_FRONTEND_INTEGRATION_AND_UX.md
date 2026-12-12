# Frontend integration and UX verification

## Contract and state boundary

The browser consumes the existing `/api/v1` session, dashboard, cases, business records,
investigations, SSE, proposal and audit routes. TypeScript now mirrors invoice, purchase-order,
receipt, payment, supplier and pagination responses. FastAPI remains authoritative for session
scope, exact Decimal claims, run state, proposal eligibility, expiry, decisions and execution.

Session bootstrapping reuses an authenticated dashboard response. A new session is created only
after a 401 during explicit bootstrap. Mid-session 401 responses are surfaced as session expiry;
old session-owned state is cleared before offering explicit recovery.

## Lifecycle and streaming

- A monotonic selection generation prevents a late case response from replacing the current case.
- One EventSource is owned by the selected run. Cleanup closes it and any terminal-refresh timer.
- Native EventSource reconnect supplies `Last-Event-ID`; PostgreSQL replay remains ordered and the
  reducer de-duplicates by sequence.
- Historical `APPROVED` and `REJECTED` streams close after replay. Active cancellation retains
  observed model/tool counts, latency and known partial provider usage.
- A synchronous mutation lock prevents duplicate gestures. Approval and execution remain separate.
  Ambiguous mutation failures perform read-only reconciliation and never replay the mutation.

## Financial and evidence semantics

Portfolio exposure is the sum of quantity and price discrepancy components from the latest
validated run per case. Superseded attempts and duplicate-payment claims are excluded, avoiding
retry and cross-category double counting. Duplicate-payment exposure is labeled separately;
missing evidence stays unknown; confirmed bank mismatch remains unquantified unless a separate
reconciliation component exists. The interface shows typed source records, payment references,
masked supplier fingerprints, validated evidence references and sanitized event details.

## Responsive and accessible behavior

Browser inspection covered 1440, 1280, 768 and 390 CSS pixels using persisted data only. No page
overflow was observed; the comparison table scrolls within its own region. Navigation collapses
without hiding accessible names. Visible mobile navigation targets verify at 44 × 44 pixels or
larger. The page has a skip link, semantic headings/tables/lists, visible focus, named controls,
live status text, reduced-motion support and focus-contained confirmation dialogs.

Automated axe and manual screen-reader testing were not performed because no axe dependency is
installed and owner manual QA was explicitly out of scope. Keyboard/dialog behavior has
deterministic component coverage and the browser accessibility tree exposed no unnamed focusable
controls on the reviewed investigation page.

## Recovery and performance

Load, session, investigation, decision and execution failures have distinct messages. Only safe
read recovery is offered; no consequential request is automatically retried. Bootstrap avoids a
duplicate dashboard call, terminal refresh avoids a duplicate run-detail call, and subscriptions
are bounded to the selected run. The eight-case demo still loads bounded history/audit collections
once for the overview; no polling or background analytics were added.
