import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { CaseQueue } from "./CaseQueue";
import type { CaseSummary } from "../types";

const cases: CaseSummary[] = [
  {
    id: "case-1",
    label: "RO-01",
    title: "Quantity exception",
    status: "OPEN",
    invoiceNumber: "INV-001",
    supplierName: "Nimbus Computing",
    invoiceAmount: "5000000.00",
    currency: "INR",
    updatedAt: "2026-12-12T00:00:00Z",
  },
  {
    id: "case-2",
    label: "RO-02",
    title: "Duplicate exception",
    status: "ACTION_EXECUTED",
    invoiceNumber: "INV-002",
    supplierName: "Cedar Office Systems",
    invoiceAmount: "120000.00",
    currency: "INR",
    updatedAt: "2026-12-12T00:00:00Z",
  },
];

describe("CaseQueue", () => {
  it("searches genuine case fields and opens the selected case", () => {
    const onSelect = vi.fn();
    render(
      <CaseQueue
        cases={cases}
        histories={{}}
        selectedId={null}
        onSelect={onSelect}
      />,
    );

    fireEvent.change(
      screen.getByPlaceholderText("Search cases, suppliers or invoices"),
      { target: { value: "Cedar" } },
    );
    expect(screen.getByText("RO-02")).toBeInTheDocument();
    expect(screen.queryByText("RO-01")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Open RO-02" }));
    expect(onSelect).toHaveBeenCalledWith("case-2");
  });

  it("shows a meaningful empty state for unmatched filters", () => {
    render(
      <CaseQueue
        cases={cases}
        histories={{}}
        selectedId={null}
        onSelect={vi.fn()}
      />,
    );
    fireEvent.change(
      screen.getByPlaceholderText("Search cases, suppliers or invoices"),
      { target: { value: "not present" } },
    );
    expect(screen.getByText("No matching cases")).toBeInTheDocument();
  });
});
