import { describe, expect, it } from "vitest";

import {
  effectiveInvestigationStatus,
  effectiveProposalState,
} from "./lifecycle";
import type { Investigation, Proposal } from "./types";

const expiredAt = "2026-12-12T00:00:00Z";
const now = new Date("2026-12-13T00:00:00Z");

const proposal = (state: string): Proposal => ({
  id: "proposal-1",
  actionType: "HOLD_INVOICE",
  payload: {},
  actionDigest: "a".repeat(64),
  state,
  boundEvidenceVersion: 1,
  expiresAt: expiredAt,
});

const run = (
  status: string,
  currentProposal: Proposal | null,
): Investigation => ({
  id: "run-1",
  caseId: "case-1",
  status,
  modelId: "model",
  modelCalls: 1,
  toolCalls: 1,
  usage: null,
  cancellationRequested: false,
  startedAt: "2026-12-12T00:00:00Z",
  completedAt: "2026-12-12T00:01:00Z",
  findings: [],
  proposal: currentProposal,
});

describe("effective lifecycle", () => {
  it.each(["PENDING_APPROVAL", "APPROVED"])(
    "expires actionable proposal state %s",
    (state) => {
      expect(effectiveProposalState(proposal(state), now)).toBe("EXPIRED");
    },
  );

  it.each(["EXECUTED", "REJECTED", "CANCELLED"])(
    "preserves terminal proposal state %s after its deadline",
    (state) => {
      expect(effectiveProposalState(proposal(state), now)).toBe(state);
    },
  );

  it("derives expired investigation display only when proposal metadata is available", () => {
    expect(
      effectiveInvestigationStatus(
        run("AWAITING_APPROVAL", proposal("PENDING_APPROVAL")),
        now,
      ),
    ).toBe("EXPIRED");
    expect(
      effectiveInvestigationStatus(run("AWAITING_APPROVAL", null), now),
    ).toBe("AWAITING_APPROVAL");
    expect(
      effectiveInvestigationStatus(run("COMPLETED", proposal("EXECUTED")), now),
    ).toBe("COMPLETED");
  });
});
