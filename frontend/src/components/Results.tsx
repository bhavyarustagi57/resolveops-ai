import {
  formatCurrency,
  formatDateTime,
  formatFindingExposure,
  formatStatus,
  shortReference,
} from "../format";
import type { AuditEvent, Investigation } from "../types";

const activeStates = new Set(["QUEUED", "RUNNING", "CANCEL_REQUESTED"]);

function emptyFindingState(run: Investigation | null) {
  if (!run)
    return [
      "Investigation not started",
      "Start an investigation to validate evidence.",
    ];
  if (activeStates.has(run.status)) {
    return [
      "Investigation in progress",
      "Validated findings will appear after evidence checks.",
    ];
  }
  if (run.status === "FAILED" || run.status === "LIMITED") {
    return [
      "Investigation did not validate findings",
      "Review the execution activity before retrying the investigation.",
    ];
  }
  if (run.status === "CANCELLED") {
    return [
      "Investigation cancelled",
      "No findings were accepted from this cancelled attempt.",
    ];
  }
  return [
    "No material exceptions found",
    "The completed investigation did not validate a material procurement exception.",
  ];
}

export function Results({
  run,
  audit,
  currency,
}: {
  run: Investigation | null;
  audit: AuditEvent[];
  currency: string;
}) {
  const emptyState = emptyFindingState(run);
  const overallExposure = run?.proposal?.payload.financialExposure;
  return (
    <div className="result-grid">
      <section className="work-section" aria-labelledby="findings-title">
        <h2 id="findings-title">Validated findings</h2>
        {!run || run.findings.length === 0 ? (
          <div className="empty-state compact">
            <strong>{emptyState[0]}</strong>
            <p>{emptyState[1]}</p>
          </div>
        ) : (
          <>
            {overallExposure !== null &&
              overallExposure !== undefined &&
              run.findings.length > 1 && (
                <div className="overall-exposure">
                  <span>Verified overall reconciliation exposure</span>
                  <strong>
                    {formatCurrency(String(overallExposure), currency)}
                  </strong>
                  <small>Component findings below are not added again.</small>
                </div>
              )}
            <ul className="findings-list">
              {run.findings.map((finding) => (
                <li className="finding-card" key={finding.id}>
                  <div className="finding-heading">
                    <div>
                      <span
                        className={`severity severity-${finding.severity.toLowerCase()}`}
                      >
                        {formatStatus(finding.severity)}
                      </span>
                      <h3>{formatStatus(finding.category)}</h3>
                    </div>
                    <strong className="finding-amount">
                      {finding.category === "SUPPLIER_BANK_MISMATCH"
                        ? "Unquantified banking risk"
                        : finding.category === "DUPLICATE_PAYMENT"
                          ? `${formatCurrency(String(finding.amount), currency)} supported duplicate-payment exposure`
                          : formatFindingExposure(finding.amount, currency)}
                    </strong>
                  </div>
                  <p>{finding.summary}</p>
                  {finding.category === "SUPPLIER_BANK_MISMATCH" && (
                    <p className="risk-note">
                      A zero reconciliation discrepancy does not mean zero
                      banking risk. Masked fingerprints require independent
                      internal verification.
                    </p>
                  )}
                  <details className="evidence-details">
                    <summary>
                      {finding.evidenceRefs.length} validated evidence
                      reference(s)
                    </summary>
                    <ul>
                      {finding.evidenceRefs.map((reference, index) => (
                        <li key={`${finding.id}-${index}`}>
                          <span>
                            {formatStatus(
                              String(reference.recordType ?? "evidence"),
                            )}
                          </span>
                          {typeof reference.fieldPath === "string" && (
                            <span>{reference.fieldPath}</span>
                          )}
                          {typeof reference.recordId === "string" && (
                            <code title={reference.recordId}>
                              Ref {shortReference(reference.recordId)}
                            </code>
                          )}
                        </li>
                      ))}
                    </ul>
                  </details>
                </li>
              ))}
            </ul>
          </>
        )}
      </section>
      <section className="work-section" aria-labelledby="audit-title">
        <h2 id="audit-title">Persistent audit history</h2>
        {audit.length === 0 ? (
          <p className="empty">No human decisions or actions recorded.</p>
        ) : (
          <ol className="audit-list">
            {audit.map((event) => (
              <li key={event.id}>
                <strong>{event.eventType.replaceAll("_", " ")}</strong>
                <span>
                  {formatStatus(event.actorType)} ·{" "}
                  {formatDateTime(event.occurredAt)}
                </span>
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  );
}
