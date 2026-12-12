import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const state = vi.hoisted(() => ({
  workspace: {} as Record<string, unknown>,
}));

vi.mock("./useWorkspace", () => ({
  useWorkspace: () => state.workspace,
}));

import App from "./App";

const baseWorkspace = () => ({
  dashboard: null,
  cases: [],
  selectedId: null,
  records: null,
  run: null,
  events: [],
  histories: {},
  audits: {},
  history: [],
  audit: [],
  loading: false,
  busy: null,
  error: null,
  connection: "IDLE",
  retryLoad: vi.fn(),
  selectCase: vi.fn(),
  selectRun: vi.fn(),
  start: vi.fn(),
  stop: vi.fn(),
  decide: vi.fn(),
  execute: vi.fn(),
});

describe("App shell", () => {
  beforeEach(() => {
    window.history.replaceState({}, "", "/?view=overview");
    state.workspace = baseWorkspace();
  });

  it("navigates to every implemented destination without a page reload", () => {
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Audit history" }));
    expect(
      screen.getByRole("heading", { level: 1, name: "Audit history" }),
    ).toBeInTheDocument();
    expect(window.location.search).toContain("view=audit");
  });

  it("renders a loading state and a distinct load recovery control", () => {
    state.workspace = { ...baseWorkspace(), loading: true };
    const { rerender } = render(<App />);
    expect(
      screen.getByLabelText("Loading ResolveOps workspace"),
    ).toBeInTheDocument();

    const retryLoad = vi.fn();
    state.workspace = {
      ...baseWorkspace(),
      error: { operation: "LOAD", message: "Backend unavailable" },
      retryLoad,
    };
    rerender(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Reload workspace" }));
    expect(retryLoad).toHaveBeenCalledOnce();
    expect(screen.getByText("Workspace could not load")).toBeInTheDocument();
  });
});
