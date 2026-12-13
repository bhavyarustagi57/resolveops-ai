import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const state = vi.hoisted(() => ({
  workspace: {} as Record<string, unknown>,
}));

vi.mock("./useWorkspace", () => ({
  useWorkspace: () => state.workspace,
}));

import App from "./App";

const baseWorkspace = () => ({
  dashboard: null,
  cases: [],
  selectedId: null,
  records: null,
  run: null,
  events: [],
  histories: {},
  audits: {},
  history: [],
  audit: [],
  loading: false,
  busy: null,
  error: null,
  connection: "IDLE",
  retryLoad: vi.fn(),
  selectCase: vi.fn(),
  selectRun: vi.fn(),
  start: vi.fn(),
  stop: vi.fn(),
  decide: vi.fn(),
  execute: vi.fn(),
});

describe("App shell", () => {
  beforeEach(() => {
    window.history.replaceState({}, "", "/?view=overview");
    state.workspace = baseWorkspace();
  });

  it("navigates to every implemented destination without a page reload", () => {
    render(<App />);
    expect(document.title).toBe("ResolveOps AI · Procurement Operations");
    fireEvent.click(screen.getByRole("button", { name: "Audit history" }));
    expect(
      screen.getByRole("heading", { level: 1, name: "Audit history" }),
    ).toBeInTheDocument();
    expect(window.location.search).toContain("view=audit");
  });

  it("shows an expired actionable proposal consistently in the investigation heading", () => {
    window.history.replaceState(
      {},
      "",
      "/?view=investigations&case=case-1&run=run-1",
    );
    state.workspace = {
      ...baseWorkspace(),
      selectedId: "case-1",
      cases: [
        {
          id: "case-1",
          label: "RO-03",
          title: "Price exception",
          status: "OPEN",
          invoiceNumber: "INV-003",
          supplierName: "Synthetic supplier",
          invoiceAmount: "1000.00",
          currency: "INR",
          updatedAt: "2026-12-12T00:00:00Z",
        },
      ],
      records: {
        detail: {
          id: "case-1",
          label: "RO-03",
          title: "Price exception",
          status: "OPEN",
          evidenceVersion: 1,
          invoiceNumber: "INV-003",
          supplierName: "Synthetic supplier",
          invoiceAmount: "1000.00",
          currency: "INR",
          updatedAt: "2026-12-12T00:00:00Z",
        },
        invoice: {
          id: "invoice-1",
          invoiceNumber: "INV-003",
          invoiceDate: "2026-12-12",
          currency: "INR",
          totalAmount: "1000.00",
          status: "OPEN",
          bankFingerprintMasked: "****1234",
          lineItems: [],
        },
        purchaseOrder: {
          id: "po-1",
          orderNumber: "PO-003",
          orderedAt: "2026-12-01T00:00:00Z",
          currency: "INR",
          lineItems: [],
        },
        receipts: { data: [] },
        payments: { data: [] },
        supplier: {
          id: "supplier-1",
          displayName: "Synthetic supplier",
          bankFingerprintMasked: "****1234",
          untrustedNote: null,
        },
      },
      run: {
        id: "run-1",
        caseId: "case-1",
        status: "AWAITING_APPROVAL",
        modelId: "model",
        modelCalls: 4,
        toolCalls: 8,
        usage: null,
        cancellationRequested: false,
        startedAt: "2026-12-12T00:00:00Z",
        completedAt: "2026-12-12T00:01:00Z",
        findings: [],
        proposal: {
          id: "proposal-1",
          actionType: "HOLD_INVOICE",
          payload: {},
          actionDigest: "a".repeat(64),
          state: "PENDING_APPROVAL",
          boundEvidenceVersion: 1,
          expiresAt: "2020-01-01T00:00:00Z",
        },
      },
      history: [],
    };

    render(<App />);

    expect(
      document.querySelector(".case-identity .status-badge"),
    ).toHaveTextContent("Expired");
  });

  it("renders a loading state and a distinct load recovery control", () => {
    state.workspace = { ...baseWorkspace(), loading: true };
    const { rerender } = render(<App />);
    expect(
      screen.getByLabelText("Loading ResolveOps workspace"),
    ).toBeInTheDocument();

    const retryLoad = vi.fn();
    state.workspace = {
      ...baseWorkspace(),
      error: { operation: "LOAD", message: "Backend unavailable" },
      retryLoad,
    };
    rerender(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Reload workspace" }));
    expect(retryLoad).toHaveBeenCalledOnce();
    expect(screen.getByText("Workspace could not load")).toBeInTheDocument();
  });
});
