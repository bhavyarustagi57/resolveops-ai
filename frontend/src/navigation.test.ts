import { describe, expect, it } from "vitest";

import { parseWorkspaceLocation, workspaceUrl } from "./navigation";

describe("workspace navigation", () => {
  it("restores a selected case and view from a safe URL", () => {
    expect(
      parseWorkspaceLocation(
        "http://localhost:5173/?view=investigations&case=case-123&run=run-456",
      ),
    ).toEqual({
      view: "investigations",
      caseId: "case-123",
      runId: "run-456",
    });
  });

  it("does not preserve unknown parameters such as session tokens", () => {
    expect(
      workspaceUrl(
        { view: "queue", caseId: "case-123", runId: null },
        "http://localhost:5173/?token=secret",
      ),
    ).toBe("/?view=queue&case=case-123");
  });
});
