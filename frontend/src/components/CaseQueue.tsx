import { useMemo, useState } from "react";

import { formatCurrency, formatDateTime, formatStatus } from "../format";
import { effectiveInvestigationStatus } from "../lifecycle";
import type { CaseSummary, Investigation } from "../types";
import { Icon } from "./Icon";

export function CaseQueue({
  cases,
  histories,
  selectedId,
  onSelect,
  compact = false,
}: {
  cases: CaseSummary[];
  histories: Record<string, Investigation[]>;
  selectedId: string | null;
  onSelect: (id: string) => void;
  compact?: boolean;
}) {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("ALL");
  const statuses = useMemo(
    () => [...new Set(cases.map((item) => item.status))].sort(),
    [cases],
  );
  const visible = useMemo(() => {
    const needle = search.trim().toLowerCase();
    return cases.filter(
      (item) =>
        (status === "ALL" || item.status === status) &&
        (!needle ||
          [item.label, item.title, item.supplierName, item.invoiceNumber].some(
            (value) => value.toLowerCase().includes(needle),
          )),
    );
  }, [cases, search, status]);

  return (
    <section
      className={compact ? "queue-panel compact" : "queue-panel"}
      aria-labelledby="queue-title"
    >
      <div className="queue-title-row">
        <div>
          <p className="eyebrow">Operations</p>
          <h2 id="queue-title">Exception queue</h2>
        </div>
        <span>
          {visible.length} of {cases.length}
        </span>
      </div>
      {!compact && (
        <div className="queue-filters">
          <label className="search-field">
            <span className="sr-only">Search exception queue</span>
            <Icon name="search" />
            <input
              type="search"
              value={search}
              placeholder="Search cases, suppliers or invoices"
              onChange={(event) => setSearch(event.target.value)}
            />
          </label>
          <label>
            <span className="sr-only">Filter by case status</span>
            <select
              value={status}
              onChange={(event) => setStatus(event.target.value)}
            >
              <option value="ALL">All statuses</option>
              {statuses.map((item) => (
                <option key={item} value={item}>
                  {formatStatus(item)}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}
      {visible.length === 0 ? (
        <div className="empty-state compact">
          <strong>No matching cases</strong>
          <p>Adjust the search or status filter.</p>
        </div>
      ) : (
        <div className="queue-table-wrap">
          <table className="queue-table">
            <thead>
              <tr>
                <th scope="col">Case</th>
                <th scope="col">Supplier / invoice</th>
                {!compact && <th scope="col">Invoice value</th>}
                <th scope="col">Investigation</th>
                {!compact && <th scope="col">Case status</th>}
                {!compact && <th scope="col">Updated</th>}
                <th scope="col">
                  <span className="sr-only">Open</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {visible.slice(0, compact ? 5 : 100).map((item) => {
                const latest = histories[item.id]?.[0];
                const latestStatus = latest
                  ? effectiveInvestigationStatus(latest)
                  : "NOT_STARTED";
                const severity = latest?.findings[0]?.severity;
                return (
                  <tr
                    className={item.id === selectedId ? "selected" : undefined}
                    key={item.id}
                  >
                    <td>
                      <strong>{item.label}</strong>
                    </td>
                    <td>
                      <strong>{item.supplierName}</strong>
                      <span>{item.invoiceNumber}</span>
                    </td>
                    {!compact && (
                      <td className="money-cell">
                        {formatCurrency(item.invoiceAmount, item.currency)}
                      </td>
                    )}
                    <td>
                      <span
                        className={`status-badge status-${latestStatus.toLowerCase()}`}
                      >
                        {formatStatus(latestStatus)}
                      </span>
                      {severity && (
                        <small>{formatStatus(severity)} finding</small>
                      )}
                    </td>
                    {!compact && <td>{formatStatus(item.status)}</td>}
                    {!compact && <td>{formatDateTime(item.updatedAt)}</td>}
                    <td>
                      <button
                        className="icon-button"
                        aria-label={`Open ${item.label}`}
                        onClick={() => onSelect(item.id)}
                      >
                        <Icon name="chevron" />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
