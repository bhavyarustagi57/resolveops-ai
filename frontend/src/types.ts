export interface CaseSummary {
  id: string;
  label: string;
  title: string;
  status: string;
  invoiceNumber: string;
  supplierName: string;
  invoiceAmount: string;
  currency: string;
  updatedAt: string;
}

export interface DashboardMetrics {
  caseCount: number;
  openCaseCount: number;
  completedCaseCount: number;
  verifiedExposure: string;
  currency: string;
}

export interface Pagination {
  page: number;
  pageSize: number;
  totalItems: number;
  totalPages: number;
}

export interface CaseListResponse {
  data: CaseSummary[];
  pagination: Pagination;
}

export interface RunEvent {
  id: string;
  sequence: number;
  eventType: string;
  payload: Record<string, unknown>;
  occurredAt: string;
}

export type EvidenceRecordType =
  | "invoice"
  | "invoice_item"
  | "purchase_order"
  | "purchase_order_item"
  | "goods_receipt"
  | "receipt_item"
  | "payment"
  | "supplier"
  | "policy";

export interface EvidenceReference {
  recordType: EvidenceRecordType;
  recordId: string;
  fieldPath: string;
  caseEvidenceVersion: number;
  policyVersion: number | null;
}

export interface Finding {
  id: string;
  category: string;
  severity: string;
  summary: string;
  amount: string | null;
  evidenceRefs: EvidenceReference[];
}

export interface Proposal {
  id: string;
  actionType: string;
  payload: Record<string, unknown>;
  actionDigest: string;
  state: string;
  boundEvidenceVersion: number;
  expiresAt: string;
}

export interface Investigation {
  id: string;
  caseId: string;
  status: string;
  modelId: string | null;
  modelCalls: number;
  toolCalls: number;
  usage: {
    reportedTokens?: number;
    knownReportedTokens?: number;
    reportedUsageComplete?: boolean;
    providerAttempts?: number;
    providerRetries?: number;
    modelLatencyMs?: number;
    toolLatencyMs?: number;
    terminalReason?: string;
  } | null;
  cancellationRequested: boolean;
  startedAt: string;
  completedAt: string | null;
  findings: Finding[];
  proposal: Proposal | null;
}

export interface InvoiceLine {
  id: string;
  lineNumber: number;
  description: string;
  invoicedQuantity: string;
  unitPrice: string;
  lineAmount: string;
}

export interface InvoiceRecord {
  id: string;
  invoiceNumber: string;
  invoiceDate: string;
  currency: string;
  totalAmount: string;
  status: string;
  bankFingerprintMasked: string;
  lineItems: InvoiceLine[];
}

export interface PurchaseOrderLine {
  id: string;
  lineNumber: number;
  sku: string;
  description: string;
  orderedQuantity: string;
  unitPrice: string;
}

export interface PurchaseOrderRecord {
  id: string;
  orderNumber: string;
  orderedAt: string;
  currency: string;
  lineItems: PurchaseOrderLine[];
}

export interface ReceiptLine {
  id: string;
  purchaseOrderItemId: string;
  receivedQuantity: string;
}

export interface ReceiptRecord {
  id: string;
  receiptReference: string;
  receivedAt: string;
  lineItems: ReceiptLine[];
}

export interface PaymentRecord {
  id: string;
  paymentReference: string;
  paidAt: string;
  currency: string;
  amount: string;
  state: string;
}

export interface SupplierRecord {
  id: string;
  displayName: string;
  bankFingerprintMasked: string;
  untrustedNote: string | null;
}

export interface CaseRecords {
  detail: CaseSummary & { evidenceVersion: number };
  invoice: InvoiceRecord;
  purchaseOrder: PurchaseOrderRecord;
  receipts: { data: ReceiptRecord[] };
  payments: { data: PaymentRecord[] };
  supplier: SupplierRecord;
}

export interface AuditEvent {
  id: string;
  eventType: string;
  actorType: string;
  occurredAt: string;
  details: Record<string, unknown>;
}
