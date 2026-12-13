import { useCallback, useEffect, useState } from "react";

import { ApprovalPanel } from "./components/ApprovalPanel";
import { AuditHistory } from "./components/AuditHistory";
import { CaseQueue } from "./components/CaseQueue";
import { Icon } from "./components/Icon";
import { InvestigationHistory } from "./components/InvestigationHistory";
import { MetricsStrip } from "./components/MetricsStrip";
import { Overview } from "./components/Overview";
import { Records } from "./components/Records";
import { Results } from "./components/Results";
import { Timeline } from "./components/Timeline";
import { formatCurrency, formatStatus } from "./format";
import { effectiveInvestigationStatus } from "./lifecycle";
import {
  parseWorkspaceLocation,
  workspaceUrl,
  type WorkspaceLocation,
  type WorkspaceView,
} from "./navigation";
import { useWorkspace } from "./useWorkspace";

const activeStates = new Set(["QUEUED", "RUNNING", "CANCEL_REQUESTED"]);
const navigation: Array<{
  view: WorkspaceView;
  label: string;
  icon: "overview" | "queue" | "investigations" | "audit";
}> = [
  { view: "overview", label: "Overview", icon: "overview" },
  { view: "queue", label: "Exception queue", icon: "queue" },
  { view: "investigations", label: "Investigations", icon: "investigations" },
  { view: "audit", label: "Audit history", icon: "audit" },
];

export default function App() {
  const [location, setLocation] = useState<WorkspaceLocation>(() =>
    parseWorkspaceLocation(window.location.href),
  );
  const workspace = useWorkspace(location.caseId, location.runId);
  const isActive = workspace.run
    ? activeStates.has(workspace.run.status)
    : false;
  const displayedRunStatus = workspace.run
    ? effectiveInvestigationStatus(workspace.run)
    : "NOT_STARTED";

  const navigate = useCallback((next: WorkspaceLocation, replace = false) => {
    const url = workspaceUrl(next);
    window.history[replace ? "replaceState" : "pushState"]({}, "", url);
    setLocation(next);
  }, []);

  useEffect(() => {
    document.title = "ResolveOps AI · Procurement Operations";
    const onPopState = () =>
      setLocation(parseWorkspaceLocation(window.location.href));
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  const openCase = (caseId: string) =>
    navigate({ view: "investigations", caseId, runId: null });
  const openRun = (runId: string) => {
    workspace.selectRun(runId);
    navigate({ view: "investigations", caseId: workspace.selectedId, runId });
  };
  const currentCase = workspace.cases.find(
    (item) => item.id === workspace.selectedId,
  );
  const pageTitle =
    navigation.find((item) => item.view === location.view)?.label ?? "Overview";

  return (
    <div className="application">
      <a className="skip-link" href="#workspace">
        Skip to workspace
      </a>
      <aside className="app-sidebar">
        <div className="brand">
          <span className="brand-mark">
            <Icon name="activity" />
          </span>
          <div>
            <strong>ResolveOps AI</strong>
            <span>Procurement operations</span>
          </div>
        </div>
        <nav aria-label="Primary navigation">
          {navigation.map((item) => (
            <button
              aria-current={location.view === item.view ? "page" : undefined}
              className={location.view === item.view ? "active" : undefined}
              key={item.view}
              onClick={() => navigate({ ...location, view: item.view })}
            >
              <Icon name={item.icon} />
              <span>{item.label}</span>
            </button>
          ))}
        </nav>
        <div className="workspace-label">
          <Icon name="shield" />
          <div>
            <strong>Synthetic demo workspace</strong>
            <span>Session-isolated procurement data</span>
          </div>
        </div>
      </aside>
      <div className="app-main">
        <header className="topbar">
          <div className="breadcrumbs" aria-label="Breadcrumb">
            <span>ResolveOps</span>
            <span>/</span>
            <strong>{pageTitle}</strong>
            {location.view === "investigations" && currentCase && (
              <>
                <span>/</span>
                <strong>{currentCase.label}</strong>
              </>
            )}
          </div>
          <div className="connectivity">
            <i
              className={
                workspace.error?.operation === "LOAD" ||
                workspace.error?.operation === "SESSION"
                  ? "offline"
                  : "online"
              }
            />
            <span>
              {workspace.error?.operation === "LOAD" ||
              workspace.error?.operation === "SESSION"
                ? "Backend unavailable"
                : "Backend connected"}
            </span>
          </div>
        </header>
        {workspace.error && (
          <div
            className={`error-banner error-${workspace.error.operation.toLowerCase()}`}
            role="alert"
          >
            <div>
              <strong>
                {workspace.error.operation === "DECISION"
                  ? "Decision was not accepted"
                  : workspace.error.operation === "EXECUTION"
                    ? "Execution was not committed"
                    : workspace.error.operation === "SESSION"
                      ? "Demo session expired"
                      : workspace.error.operation === "INVESTIGATION"
                        ? "Investigation operation failed"
                        : "Workspace could not load"}
              </strong>
              <span>{workspace.error.message}</span>
            </div>
            {(workspace.error.operation === "LOAD" ||
              workspace.error.operation === "SESSION") && (
              <button
                className="secondary"
                onClick={() => void workspace.retryLoad()}
              >
                {workspace.error.operation === "SESSION"
                  ? "Start a new demo session"
                  : "Reload workspace"}
              </button>
            )}
          </div>
        )}
        <main id="workspace" tabIndex={-1}>
          <div className="page-heading">
            <div>
              <p className="eyebrow">ResolveOps workspace</p>
              <h1>{pageTitle}</h1>
              <p>
                {location.view === "overview"
                  ? "Monitor procurement exceptions, agent investigations and controlled actions."
                  : location.view === "queue"
                    ? "Search and triage session-owned procurement exceptions."
                    : location.view === "audit"
                      ? "Review persistent human decisions and committed synthetic actions."
                      : "Inspect evidence, genuine agent activity and human authorization state."}
              </p>
            </div>
          </div>
          {workspace.loading && workspace.cases.length === 0 ? (
            <div
              className="loading-layout"
              role="status"
              aria-label="Loading ResolveOps workspace"
            >
              <div />
              <div />
              <div />
            </div>
          ) : location.view === "overview" ? (
            <Overview
              dashboard={workspace.dashboard}
              cases={workspace.cases}
              histories={workspace.histories}
              audits={workspace.audits}
              onOpenCase={openCase}
              onOpenInvestigations={() =>
                navigate({ ...location, view: "investigations" })
              }
            />
          ) : location.view === "queue" ? (
            <CaseQueue
              cases={workspace.cases}
              histories={workspace.histories}
              selectedId={workspace.selectedId}
              onSelect={openCase}
            />
          ) : location.view === "audit" ? (
            <AuditHistory cases={workspace.cases} audits={workspace.audits} />
          ) : workspace.records ? (
            <div className="investigation-page">
              <section className="case-hero">
                <div>
                  <div className="case-identity">
                    <span>{workspace.records.detail.label}</span>
                    <span
                      className={`status-badge status-${displayedRunStatus.toLowerCase()}`}
                    >
                      {formatStatus(displayedRunStatus)}
                    </span>
                  </div>
                  <h2>{workspace.records.detail.title}</h2>
                  <p>
                    {workspace.records.detail.supplierName} · Invoice{" "}
                    {workspace.records.detail.invoiceNumber}
                  </p>
                </div>
                <div className="case-value">
                  <span>Invoice value</span>
                  <strong>
                    {formatCurrency(
                      workspace.records.detail.invoiceAmount,
                      workspace.records.detail.currency,
                    )}
                  </strong>
                </div>
                <div className="run-actions">
                  {!isActive && (
                    <button
                      className="primary"
                      disabled={workspace.busy !== null}
                      onClick={() => void workspace.start()}
                    >
                      {workspace.history.length
                        ? "Start fresh investigation"
                        : "Start investigation"}
                    </button>
                  )}
                  {isActive && (
                    <button
                      className="danger"
                      disabled={
                        workspace.busy !== null ||
                        workspace.run?.status === "CANCEL_REQUESTED"
                      }
                      onClick={() => void workspace.stop()}
                    >
                      {workspace.run?.status === "CANCEL_REQUESTED"
                        ? "Stopping…"
                        : "Stop investigation"}
                    </button>
                  )}
                </div>
              </section>
              <MetricsStrip run={workspace.run} />
              <div className="investigation-grid">
                <div className="investigation-primary">
                  <Records records={workspace.records} />
                  <Results
                    run={workspace.run}
                    audit={workspace.audit}
                    currency={workspace.records.detail.currency}
                  />
                  <Timeline
                    events={workspace.events}
                    connection={workspace.connection}
                  />
                </div>
                <aside
                  className="investigation-rail"
                  aria-label="Investigation decisions and history"
                >
                  {workspace.run?.proposal ? (
                    <ApprovalPanel
                      proposal={workspace.run.proposal}
                      findings={workspace.run.findings}
                      busy={workspace.busy}
                      caseReference={{
                        id: workspace.records.detail.id,
                        label: workspace.records.detail.label,
                      }}
                      onDecide={(decision) => void workspace.decide(decision)}
                      onExecute={() => void workspace.execute()}
                    />
                  ) : (
                    <section className="decision-card">
                      <p className="eyebrow">Decision center</p>
                      <h2>No action awaiting review</h2>
                      <p>
                        The model cannot authorize business changes. Eligible
                        proposals appear here only after deterministic
                        validation.
                      </p>
                    </section>
                  )}
                  <InvestigationHistory
                    history={workspace.history}
                    selectedRunId={workspace.run?.id ?? null}
                    onSelect={openRun}
                  />
                </aside>
              </div>
            </div>
          ) : (
            <div className="empty-state">
              <strong>Select a procurement case</strong>
              <p>
                Open a queue item to inspect its business records and
                investigation history.
              </p>
            </div>
          )}
          <p className="sr-only" aria-live="polite">
            {workspace.busy
              ? `${workspace.busy} in progress`
              : workspace.run
                ? displayedRunStatus
                : "Ready"}
          </p>
        </main>
      </div>
    </div>
  );
}
