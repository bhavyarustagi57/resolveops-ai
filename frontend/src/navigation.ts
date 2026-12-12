export const workspaceViews = [
  "overview",
  "queue",
  "investigations",
  "audit",
] as const;
export type WorkspaceView = (typeof workspaceViews)[number];

export interface WorkspaceLocation {
  view: WorkspaceView;
  caseId: string | null;
  runId: string | null;
}

export function parseWorkspaceLocation(url: string): WorkspaceLocation {
  const parsed = new URL(url);
  const candidate = parsed.searchParams.get("view");
  const view = workspaceViews.includes(candidate as WorkspaceView)
    ? (candidate as WorkspaceView)
    : "overview";
  return {
    view,
    caseId: parsed.searchParams.get("case"),
    runId: parsed.searchParams.get("run"),
  };
}

export function workspaceUrl(
  location: WorkspaceLocation,
  currentUrl = window.location.href,
) {
  const parsed = new URL(currentUrl);
  const params = new URLSearchParams();
  params.set("view", location.view);
  if (location.caseId) params.set("case", location.caseId);
  if (location.runId) params.set("run", location.runId);
  return `${parsed.pathname}?${params.toString()}`;
}
