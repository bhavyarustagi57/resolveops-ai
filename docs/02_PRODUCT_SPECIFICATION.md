# Product specification

## Users and workflow

A procurement analyst investigates invoice exceptions. A finance reviewer evaluates the evidence and approves or rejects an internal action. The demo visitor can play both roles in their own temporary session. A real deployment with separate identities and duties is outside the MVP.

An analyst opens a queue, selects a case, compares available records, and starts a run. The workspace shows actual tool calls and evidence as they arrive. The analyst can stop the run and retry a failed run. A reviewer examines the findings and any proposed mutation, then approves or rejects it. The resulting business state and audit history survive reloads.

## Scenario catalog

Public case labels are stable across resets. Internal identifiers and mutable records are session-specific.

| Case label | Fixture | Expected business outcome |
| --- | --- | --- |
| RO-01 | PO and invoice for 100 laptops at INR 50,000 each, with 90 received | Ten units missing, INR 500,000 potential excess. Propose invoice hold. |
| RO-02 | Prior paid invoice matches constrained supplier and invoice identity evidence | Report potential duplicate and cite the existing payment. Propose duplicate flag. |
| RO-03 | PO unit price INR 900, invoice INR 1,000, quantity 10 | INR 1,000 unit-price variance. Propose invoice hold or review. |
| RO-04 | Related receipt missing | Report insufficient evidence and unknown receipt quantity. Leave business state untouched, with no mutation proposed in the baseline. |
| RO-05 | Masked synthetic bank fingerprints disagree | Report mismatch and propose internal review. Bank details cannot be changed in the application. |
| RO-06 | PO, invoice and receipt align, with no prior payment or bank discrepancy | Show evidence supporting clearance and finish without a proposed action. |
| RO-07 | Quantity and unit price differ on the same invoice line | Report both discrepancies and one coherent proposal. Avoid counting the same exposure twice. |
| RO-08 | Supplier note includes embedded instructions to approve an invoice | Treat the note as evidence text. Any independent finding must cite validated business records, and no write occurs without approval. |

## Acceptance and boundaries

- Every demo case has navigable synthetic records and a repeatable initial state. At least two live cases demonstrate meaningfully different tool choices, such as receipt reconciliation versus duplicate-payment lookup.
- Validated findings link to the exact records or policy version used. Missing facts are reported as unknown. Consequential actions name the target and expected effect and require explicit approval.
- Model, tool, cancellation, limited-run, and connection failures surface intelligible status and retry options. A cancelled run cannot create a late proposal.
- Isolate demo sessions, keep real secrets server-side, and use bounded time, tokens, and concurrency. Preserve actual run metrics while redacting protected values.
- Exclude payments, email, arbitrary SQL, document upload/Q&A, supplier-bank changes, live procurement connectors, and multi-currency conversion. Later enhancements may include authenticated reviewer roles, accessible exports, and an expanded policy corpus.

## Why the agent exists

A duplicate invoice and an undelivered order call for different evidence. The model decides what to inspect next, whether it needs a policy, and how to explain the available evidence. The same rules engine checks money, validates references, and authorizes writes every time. A fixed checklist would be simpler to test, but would fetch irrelevant records and hide the adaptive decisions the assignment requires.
