import type { Investigation, Proposal } from "./types";

const actionableProposalStates = new Set(["PENDING_APPROVAL", "APPROVED"]);

export function effectiveProposalState(
  proposal: Proposal,
  now = new Date(),
): string {
  const deadline = new Date(proposal.expiresAt).getTime();
  if (
    actionableProposalStates.has(proposal.state) &&
    Number.isFinite(deadline) &&
    deadline <= now.getTime()
  ) {
    return "EXPIRED";
  }
  return proposal.state;
}

export function effectiveInvestigationStatus(
  run: Investigation,
  now = new Date(),
): string {
  if (!run.proposal) return run.status;
  const proposalState = effectiveProposalState(run.proposal, now);
  if (
    proposalState === "EXPIRED" &&
    (run.status === "AWAITING_APPROVAL" || run.status === "APPROVED")
  ) {
    return "EXPIRED";
  }
  return run.status;
}
