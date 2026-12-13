import { formatDateTime, formatStatus, shortReference } from "../format";
import { effectiveInvestigationStatus } from "../lifecycle";
import type { Investigation } from "../types";

export function InvestigationHistory({
  history,
  selectedRunId,
  onSelect,
}: {
  history: Investigation[];
  selectedRunId: string | null;
  onSelect: (id: string) => void;
}) {
  return (
    <section className="history-section" aria-labelledby="history-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Persistent attempts</p>
          <h2 id="history-title">Investigation history</h2>
        </div>
        <span>
          {history.length} attempt{history.length === 1 ? "" : "s"}
        </span>
      </div>
      {history.length === 0 ? (
        <div className="empty-state compact">
          <strong>No investigations yet</strong>
          <p>Start the first evidence-backed attempt for this case.</p>
        </div>
      ) : (
        <ol className="history-list">
          {history.map((item, index) => (
            <li
              className={item.id === selectedRunId ? "selected" : undefined}
              key={item.id}
            >
              <button onClick={() => onSelect(item.id)}>
                <span className="attempt-index">
                  Attempt {history.length - index}
                </span>
                <strong>
                  {formatStatus(effectiveInvestigationStatus(item))}
                </strong>
                <span>{formatDateTime(item.startedAt)}</span>
                <code title={item.id}>Ref {shortReference(item.id)}</code>
              </button>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
