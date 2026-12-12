import { useCallback, useEffect, useRef, useState } from "react";

import {
  ApiError,
  cancelRun,
  decideProposal,
  ensureSession,
  executeProposal,
  listCases,
  loadAudit,
  loadCase,
  loadDashboard,
  loadHistory,
  startRun,
} from "./api";
import { appendEvent } from "./state";
import type {
  AuditEvent,
  CaseRecords,
  CaseSummary,
  DashboardMetrics,
  Investigation,
  RunEvent,
} from "./types";

const eventTypes = [
  "run.queued",
  "run.initialized",
  "model.call.started",
  "model.call.completed",
  "model.call.failed",
  "model.provider_attempt",
  "tool.call.requested",
  "mcp.call.completed",
  "mcp.call.failed",
  "output.validation.failed",
  "findings.validated",
  "run.cancellation_requested",
  "run.cancelled",
  "run.terminal",
  "run.interrupted",
  "run.failed",
];

const activeStates = new Set(["QUEUED", "RUNNING", "CANCEL_REQUESTED"]);
const terminalEvents = new Set([
  "run.terminal",
  "run.cancelled",
  "run.failed",
  "run.interrupted",
]);

export interface WorkspaceError {
  message: string;
  operation: "LOAD" | "SESSION" | "INVESTIGATION" | "DECISION" | "EXECUTION";
}

const messageFrom = (cause: unknown, fallback: string) =>
  cause instanceof Error ? cause.message : fallback;

const errorFor = (
  cause: unknown,
  operation: WorkspaceError["operation"],
  fallback: string,
): WorkspaceError => ({
  message: messageFrom(cause, fallback),
  operation:
    cause instanceof ApiError && cause.status === 401 ? "SESSION" : operation,
});

export function useWorkspace(
  preferredCaseId: string | null,
  preferredRunId: string | null,
) {
  const [dashboard, setDashboard] = useState<DashboardMetrics | null>(null);
  const [cases, setCases] = useState<CaseSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [records, setRecords] = useState<CaseRecords | null>(null);
  const [run, setRun] = useState<Investigation | null>(null);
  const [events, setEvents] = useState<RunEvent[]>([]);
  const [histories, setHistories] = useState<Record<string, Investigation[]>>(
    {},
  );
  const [audits, setAudits] = useState<Record<string, AuditEvent[]>>({});
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<WorkspaceError | null>(null);
  const [connection, setConnection] = useState<
    "IDLE" | "LIVE" | "RECONNECTING"
  >("IDLE");
  const booted = useRef(false);
  const selectedIdRef = useRef<string | null>(null);
  const selectionVersion = useRef(0);
  const operationInFlight = useRef(false);

  const presentError = useCallback((nextError: WorkspaceError) => {
    if (nextError.operation === "SESSION") {
      setDashboard(null);
      setCases([]);
      setSelectedId(null);
      selectedIdRef.current = null;
      setRecords(null);
      setRun(null);
      setEvents([]);
      setHistories({});
      setAudits({});
    }
    setError(nextError);
  }, []);

  const refreshCase = useCallback(
    async (
      caseId: string,
      preserveRunId?: string | null,
      expectedVersion = selectionVersion.current,
    ) => {
      const [nextRecords, nextHistory, nextAudit] = await Promise.all([
        loadCase(caseId),
        loadHistory(caseId),
        loadAudit(caseId),
      ]);
      if (
        expectedVersion !== selectionVersion.current ||
        selectedIdRef.current !== caseId
      ) {
        return nextHistory;
      }
      setRecords(nextRecords);
      setHistories((current) => ({ ...current, [caseId]: nextHistory }));
      setAudits((current) => ({ ...current, [caseId]: nextAudit }));
      setRun((current) => {
        const requested =
          preserveRunId ?? (current?.caseId === caseId ? current.id : null);
        return (
          nextHistory.find((item) => item.id === requested) ??
          nextHistory.find((item) => activeStates.has(item.status)) ??
          nextHistory[0] ??
          null
        );
      });
      return nextHistory;
    },
    [],
  );

  const bootstrap = useCallback(async () => {
    const expectedVersion = ++selectionVersion.current;
    setLoading(true);
    setError(null);
    try {
      const existingDashboard = await ensureSession();
      const [nextDashboard, casePage] = await Promise.all([
        existingDashboard ?? loadDashboard(),
        listCases(),
      ]);
      const nextCases = casePage.data;
      if (expectedVersion !== selectionVersion.current) return;
      setDashboard(nextDashboard);
      setCases(nextCases);

      const activity = await Promise.all(
        nextCases.map(async (item) => {
          const [investigations, audit] = await Promise.all([
            loadHistory(item.id),
            loadAudit(item.id),
          ]);
          return [item.id, investigations, audit] as const;
        }),
      );
      setHistories(
        Object.fromEntries(activity.map(([id, history]) => [id, history])),
      );
      setAudits(
        Object.fromEntries(activity.map(([id, , audit]) => [id, audit])),
      );

      const requestedCase = nextCases.some(
        (item) => item.id === preferredCaseId,
      )
        ? preferredCaseId
        : (nextCases[0]?.id ?? null);
      setSelectedId(requestedCase);
      selectedIdRef.current = requestedCase;
      if (requestedCase) {
        const nextRecords = await loadCase(requestedCase);
        if (expectedVersion !== selectionVersion.current) return;
        setRecords(nextRecords);
        const history =
          activity.find(([id]) => id === requestedCase)?.[1] ?? [];
        setRun(
          history.find((item) => item.id === preferredRunId) ??
            history.find((item) => activeStates.has(item.status)) ??
            history[0] ??
            null,
        );
      }
    } catch (cause) {
      const nextError = errorFor(cause, "LOAD", "Unable to load ResolveOps");
      if (expectedVersion !== selectionVersion.current) return;
      presentError(nextError);
    } finally {
      if (expectedVersion === selectionVersion.current) setLoading(false);
    }
  }, [preferredCaseId, preferredRunId, presentError]);

  useEffect(() => {
    if (booted.current) return;
    booted.current = true;
    queueMicrotask(() => void bootstrap());
  }, [bootstrap]);

  const streamedRunId = run?.id;
  const streamedRunStatus = run?.status;
  const streamedCaseId = run?.caseId;
  useEffect(() => {
    if (!streamedRunId || !streamedRunStatus || !streamedCaseId) return;
    const isActive = activeStates.has(streamedRunStatus);
    const source = new EventSource(
      `/api/v1/investigations/${streamedRunId}/events`,
    );
    source.onopen = () => setConnection(isActive ? "LIVE" : "IDLE");
    source.onerror = () => {
      if (isActive) setConnection("RECONNECTING");
      else source.close();
    };
    let disposed = false;
    let terminalTimer: number | undefined;
    const receive = (message: MessageEvent<string>) => {
      let event: RunEvent;
      try {
        event = JSON.parse(message.data) as RunEvent;
      } catch {
        return;
      }
      setEvents((current) => appendEvent(current, event));
      if (terminalEvents.has(event.eventType)) {
        source.close();
        setConnection("IDLE");
        if (isActive) {
          const expectedVersion = selectionVersion.current;
          terminalTimer = window.setTimeout(async () => {
            try {
              await refreshCase(streamedCaseId, streamedRunId, expectedVersion);
              const nextDashboard = await loadDashboard();
              if (!disposed && expectedVersion === selectionVersion.current) {
                setDashboard(nextDashboard);
              }
            } catch (cause) {
              if (!disposed)
                presentError(
                  errorFor(cause, "LOAD", "Unable to refresh investigation"),
                );
            }
          }, 250);
        }
      }
    };
    eventTypes.forEach((type) =>
      source.addEventListener(type, receive as EventListener),
    );
    return () => {
      disposed = true;
      if (terminalTimer !== undefined) window.clearTimeout(terminalTimer);
      source.close();
    };
  }, [
    streamedRunId,
    streamedRunStatus,
    streamedCaseId,
    refreshCase,
    presentError,
  ]);

  const selectCase = useCallback(
    async (caseId: string, runId?: string | null) => {
      const expectedVersion = ++selectionVersion.current;
      selectedIdRef.current = caseId;
      setSelectedId(caseId);
      setRecords(null);
      setRun(null);
      setEvents([]);
      setConnection("IDLE");
      setLoading(true);
      setError(null);
      try {
        await refreshCase(caseId, runId, expectedVersion);
      } catch (cause) {
        if (expectedVersion === selectionVersion.current) {
          presentError(errorFor(cause, "LOAD", "Unable to load case"));
        }
      } finally {
        if (expectedVersion === selectionVersion.current) setLoading(false);
      }
    },
    [refreshCase, presentError],
  );

  useEffect(() => {
    if (!booted.current || !preferredCaseId || preferredCaseId === selectedId)
      return;
    if (!cases.some((item) => item.id === preferredCaseId)) return;
    queueMicrotask(() => void selectCase(preferredCaseId, preferredRunId));
  }, [preferredCaseId, preferredRunId, selectedId, cases, selectCase]);

  const selectRun = (runId: string) => {
    const selected = selectedId
      ? histories[selectedId]?.find((item) => item.id === runId)
      : null;
    if (selected) {
      setEvents([]);
      setConnection("IDLE");
      setRun(selected);
    }
  };

  const perform = async (
    label: string,
    operationType: WorkspaceError["operation"],
    operation: () => Promise<void>,
  ) => {
    if (operationInFlight.current) return;
    operationInFlight.current = true;
    setBusy(label);
    setError(null);
    try {
      await operation();
    } catch (cause) {
      presentError(errorFor(cause, operationType, "The operation failed"));
    } finally {
      operationInFlight.current = false;
      setBusy(null);
    }
  };

  const start = () =>
    selectedId &&
    perform("start", "INVESTIGATION", async () => {
      const next = await startRun(selectedId);
      setEvents([]);
      setRun(next);
      setHistories((current) => ({
        ...current,
        [selectedId]: [next, ...(current[selectedId] ?? [])],
      }));
    });

  const stop = () =>
    run &&
    perform("stop", "INVESTIGATION", async () =>
      setRun(await cancelRun(run.id)),
    );

  const decide = (decision: "APPROVE" | "REJECT") =>
    run?.proposal &&
    selectedId &&
    perform(decision.toLowerCase(), "DECISION", async () => {
      try {
        await decideProposal(
          run.proposal!.id,
          run.proposal!.actionDigest,
          decision,
        );
      } finally {
        await refreshCase(selectedId, run.id);
      }
    });

  const execute = () =>
    run?.proposal &&
    selectedId &&
    perform("execute", "EXECUTION", async () => {
      try {
        await executeProposal(run.proposal!.id);
      } finally {
        await refreshCase(selectedId, run.id);
        const [casePage, nextDashboard] = await Promise.all([
          listCases(),
          loadDashboard(),
        ]);
        setCases(casePage.data);
        setDashboard(nextDashboard);
      }
    });

  return {
    dashboard,
    cases,
    selectedId,
    records,
    run,
    events,
    histories,
    audits,
    history: selectedId ? (histories[selectedId] ?? []) : [],
    audit: selectedId ? (audits[selectedId] ?? []) : [],
    loading,
    busy,
    error,
    connection,
    retryLoad: bootstrap,
    selectCase,
    selectRun,
    start,
    stop,
    decide,
    execute,
  };
}
