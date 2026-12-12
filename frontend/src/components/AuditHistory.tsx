import { formatDateTime, formatStatus } from "../format";
import type { AuditEvent, CaseSummary } from "../types";

export function AuditHistory({
  cases,
  audits,
}: {
  cases: CaseSummary[];
  audits: Record<string, AuditEvent[]>;
}) {
  const entries = cases
    .flatMap((item) =>
      (audits[item.id] ?? []).map((event) => ({ event, case: item })),
    )
    .sort((left, right) =>
      right.event.occurredAt.localeCompare(left.event.occurredAt),
    );
  return (
    <section className="audit-page-card" aria-labelledby="audit-history-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Immutable record</p>
          <h2 id="audit-history-title">Decision and execution history</h2>
        </div>
        <span>{entries.length} entries</span>
      </div>
      {entries.length === 0 ? (
        <div className="empty-state">
          <strong>No audit activity</strong>
          <p>
            Human decisions and committed synthetic actions will appear here.
          </p>
        </div>
      ) : (
        <ol className="audit-timeline">
          {entries.map(({ event, case: item }) => (
            <li key={event.id}>
              <span className="audit-icon">
                {event.actorType === "HUMAN" ? "H" : "S"}
              </span>
              <div>
                <strong>{formatStatus(event.eventType)}</strong>
                <p>
                  {item.label} · {item.supplierName}
                </p>
                <small>
                  {formatStatus(event.actorType)} actor ·{" "}
                  {formatDateTime(event.occurredAt)}
                </small>
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
