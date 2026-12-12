import { describe, expect, it } from "vitest";

import { formatCurrency, formatFindingExposure, formatStatus } from "./format";

describe("enterprise formatting", () => {
  it("formats INR with Indian digit grouping", () => {
    expect(formatCurrency("500000.00", "INR")).toBe("₹5,00,000");
    expect(formatCurrency("25200.50", "INR")).toBe("₹25,200.50");
  });

  it("keeps unknown exposure distinct from zero", () => {
    expect(formatFindingExposure(null, "INR")).toBe("Exposure unknown");
    expect(formatFindingExposure("0.00", "INR")).toBe(
      "₹0 reconciliation exposure",
    );
  });

  it("turns backend states into readable labels", () => {
    expect(formatStatus("AWAITING_APPROVAL")).toBe("Awaiting approval");
  });
});
