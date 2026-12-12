# UI and UX plan

Use React, TypeScript, Vite, and Tailwind CSS. Use Zod at external event boundaries only if it reduces duplication. The workspace is an operations console with a queue, record table, run timeline, and reviewer controls.

| Screen or region | Content and primary action |
| --- | --- |
| Operations overview | Session status and existing case counts linked to filtered queue views |
| Exception queue | Case ID, supplier, amount, status and last activity, with filter and row navigation |
| Investigation workspace | Case status, Start or Retry, and Stop during an active run |
| Record comparison | PO, invoice and receipt aligned by line. Show missing values explicitly. Include bank and payment sections when relevant. |
| Live timeline | Tool name, sanitized evidence preview, status and elapsed time. Expand by keyboard. Reconnect from the last event and show stale connection state. |
| Findings | Severity, plain-English summary, amounts as displayed by deterministic service, evidence links and policy version |
| Approval panel | Exact target, before and after state, reason, expiry and consequences. Approve or reject once, show outcome or stale-version error. |
| Audit history | Server-recorded actions, timestamp, session actor label, and related run |
| Execution metrics | Duration, calls, reported input/output tokens and unknown-usage indicator |

Use navy navigation, slate text, neutral surfaces and teal primary actions. Pair colors with labels or icons. Use visible focus indicators, named controls, skip navigation, semantic tables, and text contrast of at least 4.5:1 for normal text. Announce state changes succinctly via an accessible live region and avoid announcing every trace entry. Respect reduced motion. Stack regions on narrow screens and allow horizontal scroll inside wide comparison tables. Preserve logical reading order and offer a focus target for errors and approval results.

Show loading, first-run empty, no findings, insufficient evidence, provider error, rate limit, cancellation, rejected, approved, stale proposal, session expiration, and offline/reconnect states. A stopped stream alone does not tell the user a run stopped. Display server-confirmed cancellation.

Phase 3 ships a minimal React browser interface for case selection, streaming, stopping, findings and approval so testing can begin before the full visual design in Phase 4.
