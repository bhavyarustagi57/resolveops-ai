import { useState } from "react";

import { formatCurrency, formatDateTime, formatStatus } from "../format";
import { effectiveProposalState } from "../lifecycle";
import type { Finding, Proposal } from "../types";
import { ConfirmDialog } from "./ConfirmDialog";

type Confirmation = "APPROVE" | "REJECT" | "EXECUTE" | null;

export function ApprovalPanel({
  proposal,
  findings = [],
  busy,
  now = new Date(),
  caseReference,
  onDecide,
  onExecute,
}: {
  proposal: Proposal;
  findings?: Finding[];
  busy: string | null;
  now?: Date;
  caseReference?: { id: string; label: string };
  onDecide: (decision: "APPROVE" | "REJECT") => void;
  onExecute: () => void;
}) {
  const [confirmation, setConfirmation] = useState<Confirmation>(null);
  const exposure = proposal.payload.financialExposure;
  const currency = String(proposal.payload.currency ?? "INR");
  const displayState = effectiveProposalState(proposal, now);
  const expired = displayState === "EXPIRED";
  const canDecide = proposal.state === "PENDING_APPROVAL" && !expired;
  const canExecute = proposal.state === "APPROVED" && !expired;
  const rawRationale = String(
    proposal.payload.summary ?? "Evidence-backed corrective action",
  );
  const rationale = caseReference
    ? rawRationale.replaceAll(caseReference.id, caseReference.label)
    : rawRationale;
  const actionLabel = formatStatus(proposal.actionType);
  const duplicateFinding =
    proposal.actionType === "FLAG_DUPLICATE"
      ? findings.find(
          (finding) =>
            [
              "DUPLICATE_PAYMENT",
              "DUPLICATE_INVOICE",
              "DUPLICATE_PAYMENT_RISK",
            ].includes(finding.category) && finding.amount !== null,
        )
      : undefined;
  const duplicateExposure = duplicateFinding?.amount ?? undefined;

  const confirm = () => {
    if (confirmation === "APPROVE" || confirmation === "REJECT") {
      onDecide(confirmation);
    } else if (confirmation === "EXECUTE") {
      onExecute();
    }
    setConfirmation(null);
  };

  const dialogCopy = {
    APPROVE: {
      title: "Approve this exact proposal?",
      description: `Approve ${actionLabel}? Approval records your decision but does not execute the business action. The proposal digest and evidence version remain server-bound.`,
      label: "Confirm approval",
      tone: "primary" as const,
    },
    REJECT: {
      title: "Reject this proposal?",
      description: `Reject ${actionLabel}? The rejection is recorded in the immutable audit history. No business record will be changed.`,
      label: "Confirm rejection",
      tone: "danger" as const,
    },
    EXECUTE: {
      title: "Execute the approved action?",
      description: `Execute ${actionLabel}? This is a separate, consequential step. The backend will revalidate approval, expiry, evidence version and current business state before committing.`,
      label: "Confirm execution",
      tone: "danger" as const,
    },
  };
  return (
    <section className="decision-card" aria-labelledby="approval-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Decision center</p>
          <h2 id="approval-title">Human authorization</h2>
        </div>
        <span className={`status-badge status-${displayState.toLowerCase()}`}>
          {formatStatus(displayState)}
        </span>
      </div>
      <div className="decision-action">
        <span>Proposed corrective action</span>
        <strong>{formatStatus(proposal.actionType)}</strong>
      </div>
      <p className="decision-rationale">{rationale}</p>
      <dl className="impact-list">
        <div>
          <dt>Verified reconciliation exposure</dt>
          <dd>
            {exposure === null || exposure === undefined
              ? "Not established"
              : formatCurrency(String(exposure), currency)}
          </dd>
        </div>
        {duplicateExposure !== undefined && (
          <div>
            <dt>Supported duplicate-payment exposure</dt>
            <dd>{formatCurrency(duplicateExposure, currency)}</dd>
          </div>
        )}
        <div>
          <dt>Evidence version</dt>
          <dd>Version {proposal.boundEvidenceVersion}</dd>
        </div>
        <div>
          <dt>Proposal expiry</dt>
          <dd>{formatDateTime(proposal.expiresAt)}</dd>
        </div>
      </dl>
      {expired && (
        <div className="inline-notice warning" role="status">
          <strong>Expired</strong>
          <span>
            This proposal can no longer be approved or executed. Start a fresh
            investigation only after reviewing current evidence.
          </span>
        </div>
      )}
      {canDecide && (
        <div className="button-row">
          <button
            className="primary"
            disabled={busy !== null}
            onClick={() => setConfirmation("APPROVE")}
          >
            Approve exact proposal
          </button>
          <button
            className="secondary"
            disabled={busy !== null}
            onClick={() => setConfirmation("REJECT")}
          >
            Reject proposal
          </button>
        </div>
      )}
      {canExecute && (
        <button
          className="primary"
          disabled={busy !== null}
          onClick={() => setConfirmation("EXECUTE")}
        >
          Execute approved action
        </button>
      )}
      {!canDecide && !canExecute && !expired && (
        <p className="decision-complete">
          This proposal has no available decision or execution action in its
          current state.
        </p>
      )}
      {confirmation && (
        <ConfirmDialog
          title={dialogCopy[confirmation].title}
          description={dialogCopy[confirmation].description}
          confirmLabel={dialogCopy[confirmation].label}
          tone={dialogCopy[confirmation].tone}
          onClose={() => setConfirmation(null)}
          onConfirm={confirm}
        />
      )}
    </section>
  );
}
