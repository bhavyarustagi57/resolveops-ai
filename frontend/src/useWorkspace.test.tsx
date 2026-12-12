import { act, renderHook, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { CaseRecords, CaseSummary, Investigation } from "./types";

const api = vi.hoisted(() => ({
  ApiError: class ApiError extends Error {
    constructor(
      message: string,
      readonly status: number,
      readonly code: string,
    ) {
      super(message);
    }
  },
  ensureSession: vi.fn(),
  listCases: vi.fn(),
  loadDashboard: vi.fn(),
  loadCase: vi.fn(),
  loadHistory: vi.fn(),
  loadAudit: vi.fn(),
  loadRun: vi.fn(),
  startRun: vi.fn(),
  cancelRun: vi.fn(),
  decideProposal: vi.fn(),
  executeProposal: vi.fn(),
}));

vi.mock("./api", () => api);

import { useWorkspace } from "./useWorkspace";

const cases: CaseSummary[] = ["a", "b"].map((id) => ({
  id,
  label: `RO-${id}`,
  title: `Case ${id}`,
  status: "OPEN",
  invoiceNumber: `INV-${id}`,
  supplierName: `Supplier ${id}`,
  invoiceAmount: "100.00",
  currency: "INR",
  updatedAt: "2026-12-12T00:00:00Z",
}));

const records = (id: string): CaseRecords => ({
  detail: { ...cases.find((item) => item.id === id)!, evidenceVersion: 1 },
  invoice: {
    id: `invoice-${id}`,
    invoiceNumber: `INV-${id}`,
    invoiceDate: "2026-12-12",
    currency: "INR",
    totalAmount: "100.00",
    status: "PENDING_REVIEW",
    bankFingerprintMasked: "****0000",
    lineItems: [],
  },
  purchaseOrder: {
    id: `po-${id}`,
    orderNumber: `PO-${id}`,
    orderedAt: "2026-12-12",
    currency: "INR",
    lineItems: [],
  },
  receipts: { data: [] },
  payments: { data: [] },
  supplier: {
    id: `supplier-${id}`,
    displayName: `Supplier ${id}`,
    bankFingerprintMasked: "****0000",
    untrustedNote: null,
  },
});

const run: Investigation = {
  id: "run-a",
  caseId: "a",
  status: "AWAITING_APPROVAL",
  modelId: "model",
  modelCalls: 1,
  toolCalls: 1,
  usage: null,
  cancellationRequested: false,
  startedAt: "2026-12-12T00:00:00Z",
  completedAt: "2026-12-12T00:00:01Z",
  findings: [],
  proposal: {
    id: "proposal-a",
    actionType: "HOLD_INVOICE",
    payload: {},
    actionDigest: "a".repeat(64),
    state: "PENDING_APPROVAL",
    boundEvidenceVersion: 1,
    expiresAt: "2026-12-13T00:00:00Z",
  },
};

let resolveA: ((value: CaseRecords) => void) | undefined;
let eventSourceCloses: ReturnType<typeof vi.fn>[];

beforeEach(() => {
  vi.clearAllMocks();
  api.ensureSession.mockResolvedValue({
    caseCount: 2,
    openCaseCount: 2,
    completedCaseCount: 0,
    verifiedExposure: "0.00",
    currency: "INR",
  });
  api.listCases.mockResolvedValue({
    data: cases,
    pagination: { page: 1, pageSize: 100, totalItems: 2, totalPages: 1 },
  });
  api.loadDashboard.mockResolvedValue({
    caseCount: 2,
    openCaseCount: 2,
    completedCaseCount: 0,
    verifiedExposure: "0.00",
    currency: "INR",
  });
  api.loadHistory.mockImplementation((id: string) =>
    Promise.resolve(id === "a" ? [run] : []),
  );
  api.loadAudit.mockResolvedValue([]);
  api.loadCase.mockImplementation((id: string) => Promise.resolve(records(id)));
  eventSourceCloses = [];
  class EventSourceMock {
    onopen = null;
    onerror = null;
    addEventListener = vi.fn();
    close = vi.fn();
    constructor() {
      eventSourceCloses.push(this.close);
    }
  }
  vi.stubGlobal("EventSource", EventSourceMock);
});

describe("useWorkspace integration state", () => {
  it("does not allow a late case response to overwrite a newer selection", async () => {
    const { result } = renderHook(() => useWorkspace(null, null));
    await waitFor(() => expect(result.current.selectedId).toBe("a"));
    api.loadCase.mockImplementation((id: string) =>
      id === "a"
        ? new Promise<CaseRecords>((resolve) => {
            resolveA = resolve;
          })
        : Promise.resolve(records("b")),
    );

    act(() => void result.current.selectCase("a"));
    act(() => void result.current.selectCase("b"));
    await waitFor(() => expect(result.current.records?.detail.id).toBe("b"));
    await act(async () => resolveA?.(records("a")));

    expect(result.current.records?.detail.id).toBe("b");
  });

  it("reconciles authoritative state after an ambiguous decision failure without retrying", async () => {
    const { result } = renderHook(() => useWorkspace("a", "run-a"));
    await waitFor(() => expect(result.current.run?.id).toBe("run-a"));
    api.decideProposal.mockRejectedValueOnce(new TypeError("network failed"));
    api.loadHistory.mockResolvedValue([
      {
        ...run,
        status: "APPROVED",
        proposal: { ...run.proposal!, state: "APPROVED" },
      },
    ]);

    await act(async () => void (await result.current.decide("APPROVE")));

    expect(api.decideProposal).toHaveBeenCalledOnce();
    expect(api.loadHistory).toHaveBeenCalled();
    expect(result.current.run?.proposal?.state).toBe("APPROVED");
  });

  it("closes the event stream on unmount", async () => {
    const { result, unmount } = renderHook(() => useWorkspace("a", "run-a"));
    await waitFor(() => expect(result.current.run?.id).toBe("run-a"));
    await waitFor(() => expect(eventSourceCloses.length).toBeGreaterThan(0));

    unmount();

    expect(eventSourceCloses.at(-1)).toHaveBeenCalled();
  });

  it("prevents duplicate investigation starts while the first request is pending", async () => {
    let resolveStart: ((value: Investigation) => void) | undefined;
    api.startRun.mockImplementation(
      () =>
        new Promise<Investigation>((resolve) => {
          resolveStart = resolve;
        }),
    );
    const { result } = renderHook(() => useWorkspace("a", "run-a"));
    await waitFor(() => expect(result.current.selectedId).toBe("a"));

    act(() => void result.current.start());
    act(() => void result.current.start());
    expect(api.startRun).toHaveBeenCalledOnce();
    await act(async () =>
      resolveStart?.({ ...run, status: "QUEUED", proposal: null }),
    );
  });

  it("clears prior session-owned data when a later request reports session expiry", async () => {
    const { result } = renderHook(() => useWorkspace("a", "run-a"));
    await waitFor(() => expect(result.current.cases).toHaveLength(2));
    api.loadCase.mockRejectedValueOnce(
      new api.ApiError("Session expired", 401, "AUTHENTICATION_REQUIRED"),
    );

    await act(async () => void (await result.current.selectCase("b")));

    expect(result.current.error?.operation).toBe("SESSION");
    expect(result.current.cases).toEqual([]);
    expect(result.current.records).toBeNull();
    expect(result.current.histories).toEqual({});
  });
});
