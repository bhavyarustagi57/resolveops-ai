import { formatCurrency, formatDateTime, formatStatus } from "../format";
import { effectiveInvestigationStatus } from "../lifecycle";
import type {
  AuditEvent,
  CaseSummary,
  DashboardMetrics,
  Investigation,
} from "../types";
import { CaseQueue } from "./CaseQueue";

export function Overview({
  dashboard,
  cases,
  histories,
  audits,
  onOpenCase,
  onOpenInvestigations,
}: {
  dashboard: DashboardMetrics | null;
  cases: CaseSummary[];
  histories: Record<string, Investigation[]>;
  audits: Record<string, AuditEvent[]>;
  onOpenCase: (id: string) => void;
  onOpenInvestigations: () => void;
}) {
  const recentRuns = Object.values(histories)
    .flat()
    .sort((a, b) => b.startedAt.localeCompare(a.startedAt))
    .slice(0, 5);
  const caseById = new Map(cases.map((item) => [item.id, item]));
  const recentAudit = Object.values(audits)
    .flat()
    .sort((a, b) => b.occurredAt.localeCompare(a.occurredAt))
    .slice(0, 4);
  const latestFindings = cases.flatMap(
    (item) => histories[item.id]?.[0]?.findings ?? [],
  );
  const unknownCount = latestFindings.filter(
    (item) => item.amount === null,
  ).length;
  const bankRiskCount = latestFindings.filter(
    (item) => item.category === "SUPPLIER_BANK_MISMATCH",
  ).length;
  const duplicateRiskCount = latestFindings.filter(
    (item) => item.category === "DUPLICATE_PAYMENT",
  ).length;
  const statuses = cases.reduce<Record<string, number>>(
    (result, item) => ({
      ...result,
      [item.status]: (result[item.status] ?? 0) + 1,
    }),
    {},
  );

  return (
    <div className="overview-layout">
      <section className="metric-grid" aria-label="Workspace summary">
        <article>
          <span>Total procurement cases</span>
          <strong>{dashboard?.caseCount ?? "—"}</strong>
          <small>Synthetic workspace</small>
        </article>
        <article>
          <span>Open cases</span>
          <strong>{dashboard?.openCaseCount ?? "—"}</strong>
          <small>Require operational review</small>
        </article>
        <article>
          <span>Completed cases</span>
          <strong>{dashboard?.completedCaseCount ?? "—"}</strong>
          <small>Backend business state</small>
        </article>
        <article className="accent">
          <span>Verified potential reconciliation exposure</span>
          <strong>
            {dashboard
              ? formatCurrency(dashboard.verifiedExposure, dashboard.currency)
              : "—"}
          </strong>
          <small>
            Latest validated quantity and price components · not confirmed loss
          </small>
        </article>
      </section>
      <div className="overview-columns">
        <section className="status-card">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Portfolio</p>
              <h2>Case status distribution</h2>
            </div>
          </div>
          <div className="status-distribution">
            {Object.entries(statuses).map(([status, count]) => (
              <div key={status}>
                <span>{formatStatus(status)}</span>
                <div>
                  <i
                    style={{
                      width: `${cases.length ? (count / cases.length) * 100 : 0}%`,
                    }}
                  />
                </div>
                <strong>{count}</strong>
              </div>
            ))}
          </div>
          <dl className="risk-summary">
            <div>
              <dt>Duplicate-payment risk</dt>
              <dd>{duplicateRiskCount} case(s)</dd>
            </div>
            <div>
              <dt>Unquantified bank risk</dt>
              <dd>{bankRiskCount} case(s)</dd>
            </div>
            <div>
              <dt>Unknown exposure</dt>
              <dd>{unknownCount} finding(s)</dd>
            </div>
          </dl>
        </section>
        <section className="recent-card">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Agent operations</p>
              <h2>Recent investigations</h2>
            </div>
            <button className="text-button" onClick={onOpenInvestigations}>
              View all
            </button>
          </div>
          {recentRuns.length === 0 ? (
            <div className="empty-state compact">
              <strong>No investigation activity</strong>
              <p>Runs will appear after a case is investigated.</p>
            </div>
          ) : (
            <ol className="recent-list">
              {recentRuns.map((run) => {
                const item = caseById.get(run.caseId);
                const effectiveStatus = effectiveInvestigationStatus(run);
                return (
                  <li key={run.id}>
                    <div>
                      <strong>
                        {item?.label ?? "Case"} ·{" "}
                        {item?.supplierName ?? "Synthetic supplier"}
                      </strong>
                      <span>{formatDateTime(run.startedAt)}</span>
                    </div>
                    <span
                      className={`status-badge status-${effectiveStatus.toLowerCase()}`}
                    >
                      {formatStatus(effectiveStatus)}
                    </span>
                  </li>
                );
              })}
            </ol>
          )}
        </section>
      </div>
      <CaseQueue
        cases={cases}
        histories={histories}
        selectedId={null}
        onSelect={onOpenCase}
        compact
      />
      <section className="activity-card">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Controlled actions</p>
            <h2>Recent approval and execution activity</h2>
          </div>
        </div>
        {recentAudit.length === 0 ? (
          <div className="empty-state compact">
            <strong>No recent action activity</strong>
            <p>No human decision or synthetic execution has been recorded.</p>
          </div>
        ) : (
          <ol className="recent-list">
            {recentAudit.map((event) => (
              <li key={event.id}>
                <div>
                  <strong>{formatStatus(event.eventType)}</strong>
                  <span>
                    {formatStatus(event.actorType)} actor ·{" "}
                    {formatDateTime(event.occurredAt)}
                  </span>
                </div>
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  );
}
