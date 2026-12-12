# Deterministic business tool catalog

The catalog is an explicit read-only allowlist implemented in `app.tools.registry`. Prompt 3 implements the contracts and business logic only. Prompt 4 will expose these same definitions through a real MCP server and client; MCP transport is not claimed here.

## Execution boundary

The future model controls only each tool's input object. The backend creates `ToolContext(session_id, case_id)` from authenticated state and never accepts either identifier as a model argument. `execute_readonly_tool` opens an explicitly read-only transaction with the validated MCP identity, applies `app.demo_session_id` with transaction-local `set_config`, executes one allowlisted tool, validates the typed output, and rolls the read transaction back on close.

All input and output models forbid extra fields. Every result uses one of these statuses: `SUCCESS`, `NO_MATCH`, `INSUFFICIENT_EVIDENCE`, `INVALID_INPUT`, `UNAUTHORIZED`, or `OPERATIONAL_FAILURE`. Unexpected errors become a generic failure without database details. Material facts include bounded evidence references with record type, UUID, field path, and case evidence version. Policy references also include the policy version.

## Catalog

| Stable name | Select when | Model-controlled input | Typed result | Actual synthetic example |
| --- | --- | --- | --- | --- |
| `get_invoice_context` | Invoice header, lines, supplier, or current case version is needed | `{}` | `InvoiceContextResult` | RO-01 returns invoice total `5000000.00`, quantity `100.000`, and masked supplier fingerprint |
| `get_purchase_order` | Ordered quantity, agreed price, SKU, or order date is needed | `{}` | `PurchaseOrderResult` | RO-01 returns 100 units at `50000.0000` INR |
| `get_goods_receipts` | Delivery evidence or partial receipts are needed | `{}` | `ReceiptCollectionResult` | RO-01 returns 90 units; RO-04 returns `INSUFFICIENT_EVIDENCE`, never zero |
| `get_supplier` | Supplier identity, masked fingerprint, or bounded note is needed | `{}` | `SupplierResult` | RO-08 returns the note as `note_is_untrusted=true`; it is not executed |
| `get_payment_history` | A matching invoice identity may already have payment evidence | `{}` | `PaymentHistoryResult` | RO-02 returns completed payment `120000.00` for the historical invoice |
| `search_historical_invoices` | A bounded supplier invoice-number search is needed | `{"search_term":"INV-26-0002","limit":5}` | `HistoricalInvoiceCollectionResult` | RO-02 returns the historical paid invoice and excludes the current invoice |
| `get_evidence_record` | A previously returned evidence UUID needs a bounded preview | `{"record_type":"invoice","record_id":"<UUID>"}` | `EvidenceRecordResult` | RO-01 returns only allowlisted invoice fields; unrelated or absent IDs return no data |
| `reconcile_invoice` | Quantities, prices, payable amount, or exposure must be calculated | `{}` | `ReconciliationToolResult` | RO-01 returns `500000.00`; RO-07 returns `86000.00`; RO-04 remains unknown |
| `check_duplicate_payment` | Duplicate invoice/payment evidence must be classified | `{}` | `DuplicateCheckResult` | RO-02 returns `STRONG_DUPLICATE_PAID` with exact match signals and payment state |
| `compare_supplier_bank` | Invoice and approved masked bank fingerprints must be compared | `{}` | `BankComparisonResult` | RO-05 returns `MISMATCH`; a masked match remains inconclusive |
| `search_procurement_policies` | A policy rule is needed for a bounded business question | `{"query":"receipt quantity","limit":3}` | `PolicySearchResult` | Returns ranked Partial Delivery and Receipt Evidence rules with versioned references |

The machine-readable catalog is exported with `BUSINESS_TOOL_REGISTRY.export_catalog()`. Each entry contains the stable name, description, `readOnly: true`, validation JSON Schema for inputs, and serialization JSON Schema for outputs. Names are unique and unknown names are rejected rather than dynamically imported or executed.

## Permissions and failures

All tools require a valid server-owned session/case context and are read-only. There is no SQL, filesystem, shell, network, credential, payment, bank-change, approval, or arbitrary function tool. The model cannot change scope. PostgreSQL RLS hides other sessions even if a foreign identifier is supplied, and the database role has no write grants.

Input validation rejects extra authorization fields, malformed UUIDs, policy queries over 120 characters, historical searches over 60 characters, policy limits outside 1–3, and invoice-search limits outside 1–10. Output validation runs before a result can cross the future MCP boundary. No result includes fixture expected answers, hidden scenario categories, database connection details, or unmasked banking data.

Known limitation: the catalog is callable from Python but is not yet an MCP protocol surface. Prompt 4 must independently verify MCP initialization, discovery, invocation, and both schema boundaries.
