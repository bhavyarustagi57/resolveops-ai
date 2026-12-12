# Agent and MCP design

Use a single LangGraph state machine. Its state includes case and session context, starting evidence version, provider messages, fetched and validated evidence IDs, tool history, model and tool counters, actual usage when available, deadline, status and canonical proposed action. Scope and budgets come from the backend.

```mermaid
flowchart TD
  START["Load scoped case context"] --> MODEL["Ask model for next tool or final output"]
  MODEL -->|"Tool request"| VALIDATE["Validate request and available budget"]
  VALIDATE --> CALL["Run MCP tool and validate result"]
  CALL --> MODEL
  MODEL -->|"Final response"| FINAL["Validate and resolve evidence references"]
  FINAL --> PERSIST["Persist findings and eligible review proposal"]
  VALIDATE -->|"Limit, timeout or stop"| END["Record terminal outcome"]
  FINAL -->|"Invalid after bounded repair"| END
```

## Implemented business tools and MCP exposure

Scope is fixed by the server for the lifetime of the subprocess. Arguments below are the only model-settable fields. All result variants contain status, evidence references and bounded typed records.

| Read-only tool | Input | Validated output |
| --- | --- | --- |
| get_invoice_context | Empty object | Invoice, line IDs, supplier, optional PO link, bounded untrusted note and record version |
| get_purchase_order | Empty object | Related PO reference, lines, quantities, unit prices and currency or missing |
| get_goods_receipts | Empty object | Related receipt references and per-line known received quantities or missing |
| reconcile_invoice | Empty object | Matched line references, quantity and price differences, known monetary exposure, unknowns and source references |
| check_duplicate_payment | Empty object | Bounded matching invoice/payment references, states, amount, currency and match signals |
| compare_supplier_bank | Empty object | Masked synthetic fingerprint comparison status and source refs |
| search_procurement_policies | Known topic enum and limit 1–3 | Ranked excerpts, policy IDs/versions and matching tags |

Prompt 3 implements these seven approved names plus `get_supplier`, `get_payment_history`, `search_historical_invoices`, and `get_evidence_record`. The explicit registry exports validation and serialization JSON Schemas and marks all eleven tools read-only. The backend owns `ToolContext`; session and case IDs never appear in model arguments. See the [business tool catalog](14_BUSINESS_TOOL_CATALOG.md), [reconciliation rules](15_FINANCIAL_RECONCILIATION.md), and [policy retrieval design](16_POLICY_RETRIEVAL_DESIGN.md).

The production agent now launches the official MCP SDK server over stdio for each investigation,
initializes the session, discovers and compares all eleven schemas, and routes every model-selected
call through that protocol. The child receives parent-owned session/case scope and the
`resolveops_mcp` database URL through a minimal environment, never through model arguments or the
command line. The repository sets PostgreSQL RLS transaction-locally for every call.

Reconciliation is deterministic. When both price and quantity differ, compute net variance directly from invoice amount minus supported amount and use a nonoverlapping decomposition. For missing evidence return partial values with explicit unknowns. Policy retrieval uses curated topic/status metadata, tag ranking and bounded excerpts; embeddings would add another service without a clear benefit for this small catalog.

## Design and safeguards

- At runtime the provider receives native tools derived from the MCP-discovered schema after comparing them to the application allowlist. The model chooses a tool or submits final output based on available context. Model requests use one tool step at a time when supported; otherwise validate a bounded request batch before executing it. Empty tool inputs use a closed object schema. Both client and MCP server validate inputs and output variants. Every valid tool result becomes the next model input.
- Spawn the SDK stdio server with an explicit argument list and protected server-side scope. Initialize the MCP session, discover tools, and dispatch through protocol calls. Independently verify with a standalone SDK client by doing initialize, list_tools and call_tool against the seeded database, including bad inputs, unsupported tools, output schema checks and disallowed scope. Capture tool evidence and establish stderr-only subprocess logs.
- A final structured payload contains outcome, severity, findings with evidence IDs and an optional typed candidate action. Reject invented evidence references, unknown labels, conflicts with deterministic data, extra fields and unsupported targets or actions. Backend policy derives authoritative effects from verified evidence; no proposal on invalid, stale or insufficient evidence. The proposal is an inert row until the human decision endpoint authorizes the exact action.
- Use 10 model calls, 12 total tool attempts, 1,600 output tokens per model call, a 24,000 reported-token threshold, and 120 seconds overall as starting limits. Bound context and tool output size separately, preflight remaining headroom, stop after a threshold crossing, and count repair/retry work. Actual reported usage and planning estimates are distinct. Graph recursion limit is a secondary guard. One bounded retry for transient failure, within remaining time, and at most one structured-output repair. Invalid or corrupt results fail safely. Use timeouts scoped to remaining run time.
- Prompt 4 records limited, failed or succeeded terminal outcomes and keeps partial validated event
  history. The node boundaries are cancellation-compatible, but stop requests, late-result
  suppression and restart recovery remain Prompt 5 work and are not claimed here.
- Treat retrieved strings as untrusted data with explicit labels and length limits, redact previews, and render as text. The allowlist, bound case scope, read-only credentials and approval service enforce authority independently of the model. No arbitrary SQL, shell, network fetches, credentials, hidden reasoning or mutation tools enter the model context.
- The implemented narrow `google-genai` adapter pins the configured Gemini model per run, preserves
  call identity and message order, and normalizes reported usage, native tool requests and failure
  categories. It does not switch providers mid-run. A broader provider framework was intentionally
  omitted because it adds an abstraction without assignment value.

- [Official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [LangGraph graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
