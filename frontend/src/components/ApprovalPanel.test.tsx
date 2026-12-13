import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ApprovalPanel } from "./ApprovalPanel";
import type { Proposal } from "../types";

const proposal: Proposal = {
  id: "proposal-1",
  actionType: "HOLD_INVOICE",
  payload: { summary: "Quantity discrepancy", financialExposure: "500000.00" },
  actionDigest: "a".repeat(64),
  state: "PENDING_APPROVAL",
  boundEvidenceVersion: 1,
  expiresAt: "2026-12-13T12:00:00Z",
};

describe("ApprovalPanel", () => {
  it("exposes explicit approve and reject controls only while pending", () => {
    const decide = vi.fn();
    render(
      <ApprovalPanel
        proposal={proposal}
        busy={null}
        now={new Date("2026-12-12T00:00:00Z")}
        onDecide={decide}
        onExecute={vi.fn()}
      />,
    );

    fireEvent.click(
      screen.getByRole("button", { name: "Approve exact proposal" }),
    );
    fireEvent.click(screen.getByRole("button", { name: "Confirm approval" }));
    expect(decide).toHaveBeenCalledWith("APPROVE");
    expect(
      screen.queryByRole("button", { name: "Execute approved action" }),
    ).not.toBeInTheDocument();
  });

  it("requires a separate execution gesture after approval", () => {
    const execute = vi.fn();
    render(
      <ApprovalPanel
        proposal={{ ...proposal, state: "APPROVED" }}
        busy={null}
        now={new Date("2026-12-12T00:00:00Z")}
        onDecide={vi.fn()}
        onExecute={execute}
      />,
    );

    fireEvent.click(
      screen.getByRole("button", { name: "Execute approved action" }),
    );

    fireEvent.click(screen.getByRole("button", { name: "Confirm execution" }));
    expect(execute).toHaveBeenCalledOnce();
    expect(
      screen.queryByRole("button", { name: "Approve exact proposal" }),
    ).not.toBeInTheDocument();
  });

  it("marks an expired proposal and removes all consequential controls", () => {
    render(
      <ApprovalPanel
        proposal={{ ...proposal, expiresAt: "2026-12-11T12:00:00Z" }}
        busy={null}
        now={new Date("2026-12-12T00:00:00Z")}
        onDecide={vi.fn()}
        onExecute={vi.fn()}
      />,
    );

    expect(screen.getAllByText("Expired")).toHaveLength(2);
    expect(
      screen.queryByRole("button", { name: "Approve exact proposal" }),
    ).not.toBeInTheDocument();
    expect(screen.getByText(/fresh investigation/i)).toBeInTheDocument();
  });

  it.each(["EXECUTED", "REJECTED", "CANCELLED"])(
    "preserves terminal state %s after the authorization deadline",
    (state) => {
      render(
        <ApprovalPanel
          proposal={{ ...proposal, state, expiresAt: "2026-12-11T12:00:00Z" }}
          busy={null}
          now={new Date("2026-12-12T00:00:00Z")}
          onDecide={vi.fn()}
          onExecute={vi.fn()}
        />,
      );

      expect(
        screen.getByText(state[0] + state.slice(1).toLowerCase()),
      ).toBeInTheDocument();
      expect(
        screen.queryByText(/fresh investigation/i),
      ).not.toBeInTheDocument();
    },
  );

  it("separates reconciliation exposure from duplicate-payment exposure", () => {
    render(
      <ApprovalPanel
        proposal={{
          ...proposal,
          actionType: "FLAG_DUPLICATE",
          payload: {
            ...proposal.payload,
            financialExposure: "0.00",
            currency: "INR",
          },
        }}
        findings={[
          {
            id: "finding-1",
            category: "DUPLICATE_PAYMENT",
            severity: "HIGH",
            summary: "A completed payment matches the invoice.",
            amount: "120000.00",
            evidenceRefs: [],
          },
        ]}
        busy={null}
        now={new Date("2026-12-12T00:00:00Z")}
        onDecide={vi.fn()}
        onExecute={vi.fn()}
      />,
    );

    expect(
      screen.getByText("Verified reconciliation exposure"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Supported duplicate-payment exposure"),
    ).toBeInTheDocument();
    expect(screen.getByText("₹0")).toBeInTheDocument();
    expect(screen.getByText("₹1,20,000")).toBeInTheDocument();
  });

  it("maps a known case UUID to its human-readable reference", () => {
    render(
      <ApprovalPanel
        proposal={{
          ...proposal,
          payload: {
            ...proposal.payload,
            summary: "Investigate case case-uuid.",
          },
        }}
        busy={null}
        now={new Date("2026-12-12T00:00:00Z")}
        caseReference={{ id: "case-uuid", label: "RO-01" }}
        onDecide={vi.fn()}
        onExecute={vi.fn()}
      />,
    );

    expect(screen.getByText("Investigate case RO-01.")).toBeInTheDocument();
    expect(screen.queryByText(/case-uuid/)).not.toBeInTheDocument();
  });

  it("names the exact action in confirmation and traps keyboard focus", () => {
    render(
      <ApprovalPanel
        proposal={proposal}
        busy={null}
        now={new Date("2026-12-12T00:00:00Z")}
        onDecide={vi.fn()}
        onExecute={vi.fn()}
      />,
    );

    fireEvent.click(
      screen.getByRole("button", { name: "Approve exact proposal" }),
    );
    expect(screen.getByRole("dialog")).toHaveTextContent("Hold invoice");
    const cancel = screen.getByRole("button", { name: "Cancel" });
    const confirm = screen.getByRole("button", { name: "Confirm approval" });
    confirm.focus();
    fireEvent.keyDown(screen.getByRole("dialog"), { key: "Tab" });
    expect(cancel).toHaveFocus();
    cancel.focus();
    fireEvent.keyDown(screen.getByRole("dialog"), {
      key: "Tab",
      shiftKey: true,
    });
    expect(confirm).toHaveFocus();
  });
});
