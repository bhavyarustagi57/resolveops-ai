import { formatDuration } from "../format";
import type { Investigation } from "../types";

function tokenLabel(run: Investigation | null) {
  const usage = run?.usage;
  if (!usage) return "Unavailable";
  if (
    usage.reportedUsageComplete !== false &&
    usage.reportedTokens !== undefined
  ) {
    return usage.reportedTokens.toLocaleString("en-IN");
  }
  if (
    usage.knownReportedTokens !== undefined &&
    usage.knownReportedTokens > 0
  ) {
    return `${usage.knownReportedTokens.toLocaleString("en-IN")} known · partial`;
  }
  return "Unavailable · incomplete";
}

export function MetricsStrip({ run }: { run: Investigation | null }) {
  return (
    <dl className="metrics-strip" aria-label="Investigation metrics">
      <div>
        <dt>Model calls</dt>
        <dd>{run?.modelCalls ?? "—"}</dd>
      </div>
      <div>
        <dt>MCP tool calls</dt>
        <dd>{run?.toolCalls ?? "—"}</dd>
      </div>
      <div>
        <dt>Provider usage</dt>
        <dd>{tokenLabel(run)}</dd>
      </div>
      <div>
        <dt>Model latency</dt>
        <dd>{formatDuration(run?.usage?.modelLatencyMs)}</dd>
      </div>
      <div>
        <dt>Provider retries</dt>
        <dd>{run?.usage?.providerRetries ?? "—"}</dd>
      </div>
    </dl>
  );
}
