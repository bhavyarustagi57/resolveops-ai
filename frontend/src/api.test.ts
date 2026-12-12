import { afterEach, describe, expect, it, vi } from "vitest";

import { ensureSession, listCases } from "./api";

afterEach(() => vi.restoreAllMocks());

describe("ensureSession", () => {
  it("reuses an authenticated dashboard response", async () => {
    const dashboard = {
      caseCount: 8,
      openCaseCount: 8,
      completedCaseCount: 0,
      verifiedExposure: "0.00",
      currency: "INR",
    };
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify(dashboard), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    await expect(ensureSession()).resolves.toEqual(dashboard);
    expect(fetchMock).toHaveBeenCalledOnce();
  });

  it("creates an isolated demo session only after an authentication response", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(new Response("{}", { status: 401 }))
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ id: "session", expiresAt: "2026-12-12T00:00:00Z" }),
          {
            status: 201,
            headers: { "Content-Type": "application/json" },
          },
        ),
      );

    await ensureSession();

    expect(fetchMock).toHaveBeenNthCalledWith(1, "/api/v1/dashboard", {
      credentials: "include",
    });
    expect(fetchMock).toHaveBeenNthCalledWith(2, "/api/v1/sessions", {
      method: "POST",
      credentials: "include",
    });
  });
});

describe("listCases", () => {
  it("preserves pagination and serializes filters", async () => {
    const response = {
      data: [],
      pagination: { page: 2, pageSize: 20, totalItems: 0, totalPages: 0 },
    };
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify(response), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    await expect(
      listCases({ page: 2, pageSize: 20, search: "RO-01", status: "OPEN" }),
    ).resolves.toEqual(response);
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/cases?page=2&pageSize=20&search=RO-01&status=OPEN",
      { credentials: "include" },
    );
  });
});
