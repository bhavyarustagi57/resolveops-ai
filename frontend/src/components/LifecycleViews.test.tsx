import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { CaseQueue } from "./CaseQueue";
import { InvestigationHistory } from "./InvestigationHistory";
import { Overview } from "./Overview";
import type { CaseSummary, Investigation } from "../types";

const caseRecord: CaseSummary = {
  id: "case-1",
  label: "RO-03",
  title: "Price exception",
  status: "OPEN",
  invoiceNumber: "INV-003",
  supplierName: "Synthetic supplier",
  invoiceAmount: "1000.00",
  currency: "INR",
  updatedAt: "2026-12-12T00:00:00Z",
};

const expiredRun: Investigation = {
  id: "run-1",
  caseId: caseRecord.id,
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
};

describe("expired lifecycle presentation", () => {
  it("uses the effective expired state in history, queue and overview", () => {
    const history = render(
      <InvestigationHistory
        history={[expiredRun]}
        selectedRunId={expiredRun.id}
        onSelect={vi.fn()}
      />,
    );
    expect(screen.getByText("Expired")).toBeInTheDocument();
    history.unmount();

    const queue = render(
      <CaseQueue
        cases={[caseRecord]}
        histories={{ [caseRecord.id]: [expiredRun] }}
        selectedId={null}
        onSelect={vi.fn()}
      />,
    );
    expect(screen.getByText("Expired")).toBeInTheDocument();
    queue.unmount();

    render(
      <Overview
        dashboard={null}
        cases={[caseRecord]}
        histories={{ [caseRecord.id]: [expiredRun] }}
        audits={{}}
        onOpenCase={vi.fn()}
        onOpenInvestigations={vi.fn()}
      />,
    );
    expect(screen.getAllByText("Expired").length).toBeGreaterThan(0);
  });
});
