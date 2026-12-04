import type {
  ActivityLog,
  BillUploadResult,
  DemoBillScenario,
  Investigation,
  OverviewMetrics,
  RegulatoryDocument,
  RegulatorySource,
  SystemStatus,
  TariffRule,
} from "@/types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ||
  (process.env.NODE_ENV === "production" ? "/api/v1" : "http://localhost:8000/api/v1");

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    cache: "no-store",
  });
  if (!res.ok) {
    let msg = `API error (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) msg = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      // ignore non-json error body
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getSystemStatus: () => apiFetch<SystemStatus>("/system/status"),
  getOverviewMetrics: () => apiFetch<OverviewMetrics>("/system/metrics"),
  getDemoBills: () =>
    apiFetch<{ demo_bills: DemoBillScenario[] }>("/demo/bills").then((r) => r.demo_bills),
  demoBillPdfUrl: (scenarioId: string) => `${API_BASE}/demo/bills/${scenarioId}/pdf`,

  uploadBill: async (file: File): Promise<BillUploadResult> => {
    const form = new FormData();
    form.append("file", file);
    return apiFetch<BillUploadResult>("/bills/upload", {
      method: "POST",
      body: form,
    });
  },

  startInvestigation: (payload: {
    bill_upload_id?: string | null;
    demo_bill_id?: string | null;
    complaint_text?: string;
    input_channel?: string;
    override_fields?: Record<string, any>;
  }) =>
    apiFetch<Investigation>("/investigations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  listInvestigations: () => apiFetch<Investigation[]>("/investigations"),
  getInvestigation: (id: string) => apiFetch<Investigation>(`/investigations/${id}`),

  updateComplaint: (
    investigationId: string,
    payload: {
      subject?: string;
      recipient_office?: string;
      body_text?: string;
      consumer_approved?: boolean;
    }
  ) =>
    apiFetch(`/investigations/${investigationId}/complaint`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  reportPdfUrl: (investigationId: string) =>
    `${API_BASE}/investigations/${investigationId}/report.pdf`,

  getRegulatorySources: () => apiFetch<RegulatorySource[]>("/regulatory/sources"),
  getRegulatoryDocuments: () => apiFetch<RegulatoryDocument[]>("/regulatory/documents"),
  getTariffRules: (verificationStatus?: string) =>
    apiFetch<TariffRule[]>(
      verificationStatus
        ? `/regulatory/rules?verification_status=${encodeURIComponent(verificationStatus)}`
        : "/regulatory/rules"
    ),

  createSource: (payload: {
    name: string;
    authority: string;
    disco_scope: string;
    utility_type: string;
    source_url: string;
    notes?: string;
  }) =>
    apiFetch<RegulatorySource>("/admin/sources", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  scanSource: (sourceId: string) =>
    apiFetch(`/admin/sources/${sourceId}/scan`, { method: "POST" }),

  scanAllSources: () => apiFetch("/admin/sources/scan-all", { method: "POST" }),

  reviewRule: (
    ruleId: string,
    payload: { decision: "approve" | "reject" | "mark_conflicted"; reviewer_name: string; notes?: string }
  ) =>
    apiFetch<TariffRule>(`/admin/rules/${ruleId}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  getActivityLogs: () => apiFetch<ActivityLog[]>("/admin/activity"),
};
