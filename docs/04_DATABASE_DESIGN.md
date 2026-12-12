# Database design

All mutable business records and all execution rows are scoped to a demo session. Clone fixtures into each session in one transaction. The policy corpus is shared, immutable per version, and contains only fictional policies. Each case has a session-local label, displayed as RO-01 through RO-08. IDs are opaque and never authorize access on their own.

```mermaid
erDiagram
  DEMO_SESSION ||--o{ INVESTIGATION_CASE : owns
  DEMO_SESSION ||--o{ SUPPLIER : owns
  SUPPLIER ||--o{ PURCHASE_ORDER : serves
  SUPPLIER ||--o{ INVOICE : issues
  PURCHASE_ORDER ||--|{ PO_ITEM : contains
  PURCHASE_ORDER ||--o{ GOODS_RECEIPT : receives
  GOODS_RECEIPT ||--|{ RECEIPT_ITEM : contains
  PO_ITEM ||--o{ RECEIPT_ITEM : reconciles
  INVOICE ||--|{ INVOICE_ITEM : contains
  INVOICE ||--o{ PAYMENT : records
  PO_ITEM ||--o{ INVOICE_ITEM : reconciles
  INVOICE ||--o{ INVESTIGATION_CASE : concerns
  INVESTIGATION_CASE ||--o{ AGENT_RUN : starts
  AGENT_RUN ||--o{ TOOL_EXECUTION : records
  AGENT_RUN ||--o{ RUN_EVENT : streams
  AGENT_RUN ||--o{ FINDING : produces
  POLICY_DOCUMENT }o--o{ FINDING : informs
  AGENT_RUN ||--o| ACTION_PROPOSAL : proposes
  ACTION_PROPOSAL ||--o| APPROVAL : receives
  INVESTIGATION_CASE ||--o{ AUDIT_EVENT : records
```

| Entities | Key fields, constraints and access paths |
| --- | --- |
| Demo sessions | UUID, created/expires UTC, unique opaque token reference or signed identifier. Index expires_at for cleanup. |
| Suppliers | Session, business key, display name, masked bank fingerprint and untrusted note. Unique business key per session. |
| Purchase orders and items | Supplier, order number, currency, line number, SKU, ordered quantity and unit price. Unique order number per session and line per order. |
| Invoices and items | Supplier, optional PO association, normalized invoice number, currency and invoice status. Items reference PO lines where known. Use an index on session/supplier/normalized number for duplicate lookup. Repeated invoice numbers are valid evidence. |
| Goods receipts and receipt items | PO, receipt reference, receipt date and per-line quantity. Index session/PO and session/PO item. Preserve multiple receipts. An absent receipt yields unknown evidence. |
| Payments | Invoice, supplier evidence through invoice, currency, amount, state and stable synthetic payment reference. Index session/invoice/state. |
| Policy documents | Policy key and version, title, body, tags and effective date. Unique key/version and deterministic tag ranking. Store immutable versions. |
| Investigation cases | Session, case label, invoice, state, monotonic evidence version. Unique session/label. Queue index on session/status/updated_at. |
| Agent runs and events | Case, base version, status, time, model, usage, limits and cancellation intent. Partial unique active run per session/case. Ordered unique run/sequence for replay. |
| Tool executions and findings | Schema version, tool name, status, timing and sanitized result metadata. Findings persist typed categories and validated provenance references with policy versions when used. Index run and sequence. |
| Action proposals and approvals | At most one proposal per run. Persist session, case, bound version, action type, target IDs, typed payload, canonical action digest, expiry and state. One review decision per proposal and session-local idempotency key. |
| Audit events | Append-only through services. Capture case, time, actor type, event type and related proposal/run. Index session/case/time. An internal review task can be represented as a review state and audit reference in the MVP. |

Use composite foreign keys containing session ID on scoped relationships to prevent accidental cross-session links. Require scoped repository methods and authorization checks before reads, event replay and writes. Index common composite lookups. Use database checks for allowed statuses, nonnegative amounts and quantities, and supported currency. Keep UTC timestamps. Use NUMERIC(18,2) for amounts, NUMERIC(18,4) for unit price and NUMERIC(14,3) for quantities. Use Python Decimal and decimal strings in JSON. MVP currency is INR. Round to paise under one explicit documented rounding rule. Compare like currencies, linked line items and known units only.

Capture evidence version at run start. Route any evidence-changing operation through a case version increment, locking the affected cases in stable order if evidence is shared. Detect drift at output finalization. On review, lock the case then proposal, confirm session, eligibility, expiry and version, and verify the canonical payload and action preconditions. Commit the review decision, permitted case/invoice mutation, version increment and audit row together. An identical retried request returns its committed result, while conflicting decisions fail. Rejection records only review and audit state. Session expiry removes synthetic session data according to a documented retention window. Shared policy versions survive cleanup.
