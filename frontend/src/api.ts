import type {
  AuditEvent,
  CaseListResponse,
  CaseRecords,
  DashboardMetrics,
  Investigation,
} from "./types";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, { credentials: "include", ...init });
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as {
      error?: { code?: string; message?: string };
    } | null;
    throw new ApiError(
      body?.error?.message ?? `Request failed (${response.status})`,
      response.status,
      body?.error?.code ?? "REQUEST_FAILED",
    );
  }
  return (await response.json()) as T;
}

const mutationHeaders = {
  "Content-Type": "application/json",
  "X-ResolveOps-CSRF": "1",
};

export async function ensureSession(): Promise<DashboardMetrics | null> {
  const dashboard = await fetch("/api/v1/dashboard", {
    credentials: "include",
  });
  if (dashboard.ok) return (await dashboard.json()) as DashboardMetrics;
  if (dashboard.status !== 401)
    throw new ApiError(
      "Unable to verify session",
      dashboard.status,
      "SESSION_CHECK_FAILED",
    );
  await request("/api/v1/sessions", { method: "POST" });
  return null;
}

export async function listCases({
  page = 1,
  pageSize = 100,
  search,
  status,
}: {
  page?: number;
  pageSize?: number;
  search?: string;
  status?: string;
} = {}): Promise<CaseListResponse> {
  const query = new URLSearchParams({
    page: String(page),
    pageSize: String(pageSize),
  });
  if (search) query.set("search", search);
  if (status) query.set("status", status);
  return request<CaseListResponse>(`/api/v1/cases?${query}`);
}

export async function loadDashboard(): Promise<DashboardMetrics> {
  return request<DashboardMetrics>("/api/v1/dashboard");
}

export async function loadCase(caseId: string): Promise<CaseRecords> {
  const [detail, invoice, purchaseOrder, receipts, payments, supplier] =
    await Promise.all([
      request<CaseRecords["detail"]>(`/api/v1/cases/${caseId}`),
      request<CaseRecords["invoice"]>(`/api/v1/cases/${caseId}/invoice`),
      request<CaseRecords["purchaseOrder"]>(
        `/api/v1/cases/${caseId}/purchase-order`,
      ),
      request<CaseRecords["receipts"]>(
        `/api/v1/cases/${caseId}/goods-receipts`,
      ),
      request<CaseRecords["payments"]>(`/api/v1/cases/${caseId}/payments`),
      request<CaseRecords["supplier"]>(`/api/v1/cases/${caseId}/supplier`),
    ]);
  return { detail, invoice, purchaseOrder, receipts, payments, supplier };
}

export async function loadHistory(caseId: string): Promise<Investigation[]> {
  return (
    await request<{ data: Investigation[] }>(
      `/api/v1/cases/${caseId}/investigations`,
    )
  ).data;
}

export async function loadRun(runId: string): Promise<Investigation> {
  return request(`/api/v1/investigations/${runId}`);
}

export async function loadAudit(caseId: string): Promise<AuditEvent[]> {
  return (
    await request<{ data: AuditEvent[] }>(
      `/api/v1/cases/${caseId}/audit-events`,
    )
  ).data;
}

export async function startRun(caseId: string): Promise<Investigation> {
  return request(`/api/v1/cases/${caseId}/investigations`, {
    method: "POST",
    headers: mutationHeaders,
    body: JSON.stringify({
      objective:
        "Investigate this authorized procurement exception and recommend a safe next step.",
    }),
  });
}

export async function cancelRun(runId: string): Promise<Investigation> {
  return request(`/api/v1/investigations/${runId}/cancellation`, {
    method: "POST",
    headers: mutationHeaders,
  });
}

export async function decideProposal(
  proposalId: string,
  actionDigest: string,
  decision: "APPROVE" | "REJECT",
): Promise<void> {
  await request(`/api/v1/proposals/${proposalId}/decisions`, {
    method: "POST",
    headers: { ...mutationHeaders, "Idempotency-Key": crypto.randomUUID() },
    body: JSON.stringify({ decision, actionDigest }),
  });
}

export async function executeProposal(proposalId: string): Promise<void> {
  await request(`/api/v1/proposals/${proposalId}/execution`, {
    method: "POST",
    headers: mutationHeaders,
  });
}
