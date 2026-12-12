import { describe, expect, it } from "vitest";

import { appendEvent } from "./state";
import type { RunEvent } from "./types";

const event = (sequence: number): RunEvent => ({
  id: crypto.randomUUID(),
  sequence,
  eventType: "tool.call.requested",
  payload: { tool: `tool-${sequence}` },
  occurredAt: "2026-12-11T00:00:00Z",
});

describe("appendEvent", () => {
  it("deduplicates reconnect replay and preserves sequence order", () => {
    const result = [event(3), event(1), event(2), event(2)].reduce(
      appendEvent,
      [],
    );

    expect(result.map((item) => item.sequence)).toEqual([1, 2, 3]);
  });
});
