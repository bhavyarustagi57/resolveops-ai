# Financial reconciliation

Reconciliation is deterministic Python and PostgreSQL `NUMERIC` arithmetic. It does not ask a model to calculate money. Quantities use three decimal places, unit prices four, and money two. Python uses `Decimal`; each monetary result is rounded to paise with `ROUND_HALF_UP`.

## Per-line calculation

For an invoice line with known, linked evidence:

- `supported_quantity = min(invoiced_quantity, ordered_quantity, received_quantity)`
- `expected_payable = supported_quantity × agreed_unit_price`
- `potential_exposure = max(invoiced_line_amount − expected_payable, 0)`
- `quantity_component = max(invoiced_quantity − supported_quantity, 0) × invoiced_unit_price`
- `price_component = supported_quantity × max(invoiced_unit_price − agreed_unit_price, 0)`

The potential exposure is calculated directly from invoiced amount minus supported payable amount. The two explanatory components partition the variance without counting the same units twice. When the line amount equals invoiced quantity times invoiced unit price, the components equal the direct exposure.

RO-01 supports 90 of 100 invoiced laptops at INR 50,000. Expected payable is INR 4,500,000 and potential exposure is INR 500,000.

RO-07 supports 42 of 50 invoiced drills. Eight unsupported units at the invoiced INR 7,600 contribute INR 60,800. The INR 600 price variance on 42 supported units contributes INR 25,200. Direct exposure is INR 380,000 invoiced minus INR 294,000 supported, or INR 86,000. The two components sum to the same INR 86,000.

## Aggregation and evidence gaps

Receipt quantities are summed across all linked partial receipts. Multi-line invoices reconcile each linked line and then sum exact line amounts. Aggregation occurs only when currencies agree and every material link is usable.

Missing receipt evidence is `None`, not zero. A missing PO line, missing agreed price, missing receipt, incompatible currency, or inconsistent line amount marks that line `INSUFFICIENT_EVIDENCE`. The tool may report a bounded known-exposure subtotal, but it does not publish a complete expected payable or total potential exposure. A mismatch between the invoice header and line sum also blocks a verified aggregate.

Accepted quantity is returned as `null` because the current schema does not separately represent inspection acceptance. Currency conversion is deliberately absent. Negative quantities and amounts are rejected by both domain logic and database constraints.

`amount_actually_paid` is separate from `potential_exposure`. It sums only completed payments for the current invoice in the same currency. A discrepancy is never described as actual loss merely because it exists.

## Duplicate and payment classification

Duplicate detection excludes the current invoice and examines at most ten historical invoices for the same session-scoped supplier. Deterministic signals are supplier, normalized invoice number, amount, currency, and purchase order. A strong classification requires all five. A normalized-number match with additional evidence can be `POSSIBLE_DUPLICATE`; amount alone is `SIMILAR_LEGITIMATE`.

Strong candidates are split into `STRONG_DUPLICATE_PAID` and `STRONG_DUPLICATE_UNPAID` using recorded payment state. These are rule classifications, not confidence probabilities. The tool returns the historical invoice/payment IDs and exact signals supporting the classification.

## Supplier bank comparison

Only fictional masked fingerprints are compared. Different values produce `MISMATCH` and require independent internal verification. Equal masked values produce `MASKED_MATCH_INCONCLUSIVE` because matching suffixes do not establish complete account identity. Missing values are insufficient evidence. The tool cannot transfer money, alter banking data, or contact suppliers.
