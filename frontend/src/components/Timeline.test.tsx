import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Timeline } from "./Timeline";

describe("Timeline", () => {
  it("shows the sanitized provider retry message", () => {
    render(
      <Timeline
        connection="LIVE"
        events={[
          {
            id: "event-1",
            sequence: 1,
            eventType: "model.provider_attempt",
            payload: {
              message:
                "The model service was temporarily unavailable; retrying safely.",
            },
            occurredAt: "2026-12-11T00:00:00Z",
          },
        ]}
      />,
    );

    expect(
      screen.getByText(
        "The model service was temporarily unavailable; retrying safely.",
      ),
    ).toBeInTheDocument();
  });

  it("renders persisted historical activity with expandable technical details", () => {
    render(
      <Timeline
        connection="IDLE"
        events={[
          {
            id: "event-8",
            sequence: 8,
            eventType: "mcp.call.completed",
            payload: {
              tool: "reconcile_invoice",
              status: "OK",
              durationMs: 42,
            },
            occurredAt: "2026-12-11T00:00:08Z",
          },
        ]}
      />,
    );

    expect(screen.getByText("Reconciliation completed")).toBeInTheDocument();
    expect(screen.getByText("Event 8")).toBeInTheDocument();
    expect(screen.getByText(/mcp.call.completed/)).toBeInTheDocument();
    const disclosure = screen.getByText("Technical details").closest("details");
    expect(disclosure).toBeInTheDocument();
    expect(disclosure?.querySelector("dl")).toBeInTheDocument();
    expect(disclosure?.querySelectorAll("dt")).toHaveLength(2);
    expect(disclosure?.querySelectorAll("dd")).toHaveLength(2);
  });
});
