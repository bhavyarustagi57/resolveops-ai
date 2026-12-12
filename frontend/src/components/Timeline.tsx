import { formatDateTime, formatDuration, formatStatus } from "../format";
import type { RunEvent } from "../types";

const eventLabels: Record<string, string> = {
  "run.queued": "Investigation queued",
  "run.initialized": "Investigation initialized",
  "model.call.started": "Model request started",
  "model.call.completed": "Model request completed",
  "model.call.failed": "Model request failed",
  "model.provider_attempt": "Provider attempt recorded",
  "tool.call.requested": "Evidence tool requested",
  "mcp.call.completed": "Evidence tool completed",
  "mcp.call.failed": "Evidence tool failed",
  "output.validation.failed": "Structured output required repair",
  "findings.validated": "Findings validated",
  "run.cancellation_requested": "Cancellation requested",
  "run.cancelled": "Investigation cancelled",
  "run.terminal": "Investigation finished",
  "run.interrupted": "Investigation interrupted",
  "run.failed": "Investigation failed",
};

const toolLabels: Record<string, string> = {
  reconcile_invoice: "Reconciliation",
  get_invoice_context: "Invoice context",
  get_purchase_order: "Purchase order",
  get_goods_receipts: "Goods receipts",
  check_duplicate_payment: "Duplicate-payment check",
  get_payment_history: "Payment history",
  search_historical_invoices: "Historical invoice search",
  get_supplier: "Supplier evidence",
  compare_supplier_bank: "Bank fingerprint comparison",
  search_procurement_policies: "Policy search",
  get_evidence_record: "Evidence record",
};

function eventLabel(event: RunEvent) {
  if (
    event.eventType === "mcp.call.completed" &&
    typeof event.payload.tool === "string"
  ) {
    return `${toolLabels[event.payload.tool] ?? formatStatus(event.payload.tool)} completed`;
  }
  return (
    eventLabels[event.eventType] ??
    formatStatus(event.eventType.replaceAll(".", " "))
  );
}

export function Timeline({
  events,
  connection,
}: {
  events: RunEvent[];
  connection: string;
}) {
  return (
    <section className="timeline-section" aria-labelledby="timeline-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Agent activity</p>
          <h2 id="timeline-title">Investigation execution</h2>
        </div>
        <span className={`connection ${connection.toLowerCase()}`}>
          {connection === "LIVE"
            ? "Live"
            : connection === "RECONNECTING"
              ? "Recovering"
              : "Stored"}
        </span>
      </div>
      {events.length === 0 ? (
        <p className="empty">
          Select an investigation to review its persisted model and MCP
          activity.
        </p>
      ) : (
        <ol className="timeline">
          {events.map((event) => (
            <li key={event.sequence}>
              <span className="timeline-marker" aria-hidden="true" />
              <div className="timeline-content">
                <div className="timeline-heading">
                  <strong>{eventLabel(event)}</strong>
                  <time dateTime={event.occurredAt}>
                    {formatDateTime(event.occurredAt)}
                  </time>
                </div>
                <div className="timeline-meta">
                  <span>Event {event.sequence}</span>
                  {typeof event.payload.status === "string" && (
                    <span>{formatStatus(event.payload.status)}</span>
                  )}
                  {typeof event.payload.latencyMs === "number" && (
                    <span>{formatDuration(event.payload.latencyMs)}</span>
                  )}
                  {typeof event.payload.durationMs === "number" && (
                    <span>{formatDuration(event.payload.durationMs)}</span>
                  )}
                </div>
                {typeof event.payload.message === "string" && (
                  <p>{event.payload.message}</p>
                )}
                <details className="technical-details">
                  <summary>Technical details</summary>
                  <dl>
                    <div>
                      <dt>Event type</dt>
                      <dd>
                        <code>{event.eventType}</code>
                      </dd>
                    </div>
                    {typeof event.payload.tool === "string" && (
                      <div>
                        <dt>Tool</dt>
                        <dd>
                          <code>{event.payload.tool}</code>
                        </dd>
                      </div>
                    )}
                    {typeof event.payload.call === "number" && (
                      <div>
                        <dt>Call</dt>
                        <dd>{event.payload.call}</dd>
                      </div>
                    )}
                    {typeof event.payload.attempt === "number" && (
                      <div>
                        <dt>Attempt</dt>
                        <dd>{event.payload.attempt}</dd>
                      </div>
                    )}
                  </dl>
                </details>
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
