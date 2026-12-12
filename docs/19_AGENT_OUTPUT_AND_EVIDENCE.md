# Agent output and evidence validation

`InvestigationOutput` is the only accepted final shape. It contains status, summary, discrepancy
categories, evidence-backed findings, optional exact financial exposure and currency, missing
information, policy references, one allowlisted action category, the approval flag, and
limitations. Extra fields are rejected.

Unknown exposure is `null`, never zero. Currency may remain known when exposure is unknown, as in
RO-04. A non-null amount always requires currency. Exact `Decimal` values are checked against
successful deterministic results:

- reconciliation supplies complete potential exposure;
- `STRONG_DUPLICATE_PAID` supplies the exact completed historical payment amount; and
- any other amount is rejected.

Every cited evidence reference must have been returned by a successful scoped tool call and must
match record type, UUID, field path, case evidence version, and policy version. The existing
database evidence validator independently checks ownership and current version.

Action proposals are inert. Deterministic eligibility is narrower than human approval:

| Proposed category | Required evidence |
| --- | --- |
| `HOLD_INVOICE` | Positive complete reconciliation exposure |
| `FLAG_DUPLICATE` | Strong deterministic duplicate classification with payment evidence |
| `CREATE_REVIEW_TASK` | Masked-bank mismatch requiring independent verification |
| `REQUEST_RECEIPT_EVIDENCE` | Missing receipt or incomplete reconciliation |
| `NO_ACTION` | Always allowed |

Human approval does not make unsupported evidence valid. Prompt 4 persists eligible proposals in
`PENDING_APPROVAL` state but implements no decision or business mutation.

Gemini first attempts normal native-tool completion. Malformed or unsupported output receives one
counted repair request containing only the already retrieved exact references, deterministic
financial facts, and eligible actions. The provider receives a deliberately simple structural
JSON Schema; strict Pydantic and evidence validation remain authoritative. A second failure ends
with `OUTPUT_VALIDATION_FAILED`.
