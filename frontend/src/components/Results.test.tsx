import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Results } from "./Results";
import type { Investigation } from "../types";

const run = (overrides: Partial<Investigation>): Investigation => ({
  id: "run-1",
  caseId: "case-1",
  status: "COMPLETED",
  modelId: "model",
  modelCalls: 4,
  toolCalls: 8,
  usage: null,
  cancellationRequested: false,
  startedAt: "2026-12-12T00:00:00Z",
  completedAt: "2026-12-12T00:01:00Z",
  findings: [],
  proposal: null,
  ...overrides,
});

describe("Results", () => {
  it("describes a clean completed run without implying work is pending", () => {
    render(<Results run={run({})} audit={[]} currency="INR" />);

    expect(
      screen.getByText("No material exceptions found"),
    ).toBeInTheDocument();
    expect(
      screen.queryByText("No validated findings yet."),
    ).not.toBeInTheDocument();
  });

  it("does not describe zero reconciliation exposure as zero banking risk", () => {
    render(
      <Results
        audit={[]}
        currency="INR"
        run={run({
          findings: [
            {
              id: "finding-1",
              category: "SUPPLIER_BANK_MISMATCH",
              severity: "HIGH",
              summary: "Masked fingerprints differ.",
              amount: "0.00",
              evidenceRefs: [
                {
                  recordType: "supplier",
                  recordId: "supplier-1",
                  fieldPath: "bank_fingerprint_masked",
                  caseEvidenceVersion: 1,
                  policyVersion: null,
                },
              ],
            },
          ],
        })}
      />,
    );

    expect(screen.getByText(/Unquantified banking risk/i)).toBeInTheDocument();
    expect(
      screen.getByText(/zero reconciliation discrepancy/i),
    ).toBeInTheDocument();
  });

  it("keeps duplicate-payment exposure distinct from reconciliation exposure", () => {
    render(
      <Results
        audit={[]}
        currency="INR"
        run={run({
          findings: [
            {
              id: "duplicate",
              category: "DUPLICATE_PAYMENT",
              severity: "HIGH",
              summary: "A completed payment matches the invoice.",
              amount: "120000.00",
              evidenceRefs: [],
            },
          ],
        })}
      />,
    );

    expect(
      screen.getByText(/supported duplicate-payment exposure/i),
    ).toBeInTheDocument();
    expect(
      screen.queryByText(/reconciliation exposure/i),
    ).not.toBeInTheDocument();
  });

  it("renders specific RO-01 and RO-02 evidence references", () => {
    render(
      <Results
        audit={[]}
        currency="INR"
        run={run({
          findings: [
            {
              id: "quantity",
              category: "QUANTITY_DISCREPANCY",
              severity: "HIGH",
              summary: "Received quantity is lower than invoiced quantity.",
              amount: "60800.00",
              evidenceRefs: [
                {
                  recordType: "invoice_item",
                  recordId: "a1b2c3d4-1111-2222-3333-444444444444",
                  fieldPath: "quantities_and_price",
                  caseEvidenceVersion: 1,
                  policyVersion: null,
                },
              ],
            },
            {
              id: "duplicate",
              category: "DUPLICATE_PAYMENT",
              severity: "HIGH",
              summary: "A completed payment matches the invoice.",
              amount: "120000.00",
              evidenceRefs: [
                {
                  recordType: "payment",
                  recordId: "deadbeef-1111-2222-3333-444444444444",
                  fieldPath: "record",
                  caseEvidenceVersion: 1,
                  policyVersion: null,
                },
              ],
            },
          ],
        })}
      />,
    );

    expect(screen.getByText("Invoice item")).toBeInTheDocument();
    expect(screen.getByText("Quantities and price")).toBeInTheDocument();
    expect(screen.getByText("Ref A1B2C3D4")).toBeInTheDocument();
    expect(screen.getByText("Payment")).toBeInTheDocument();
    expect(screen.getByText("Record")).toBeInTheDocument();
    expect(screen.getByText("Ref DEADBEEF")).toBeInTheDocument();
    expect(screen.queryByText(/^Evidence$/)).not.toBeInTheDocument();
  });
});
