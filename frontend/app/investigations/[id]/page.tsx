"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Download,
  ExternalLink,
  FileCheck2,
  Info,
  Loader2,
  Save,
} from "lucide-react";
import { api } from "@/services/api";
import type { Investigation } from "@/types";
import { VerdictBadge } from "@/components/VerdictBadge";

export default function InvestigationDetailPage() {
  const params = useParams<{ id: string }>();
  const id = params?.id;

  const [inv, setInv] = useState<Investigation | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [subject, setSubject] = useState("");
  const [recipient, setRecipient] = useState("");
  const [bodyText, setBodyText] = useState("");
  const [approved, setApproved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveMsg, setSaveMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    api
      .getInvestigation(id)
      .then((data) => {
        setInv(data);
        if (data.complaint_draft) {
          setSubject(data.complaint_draft.subject);
          setRecipient(data.complaint_draft.recipient_office);
          setBodyText(data.complaint_draft.body_text);
          setApproved(data.complaint_draft.consumer_approved);
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [id]);

  const handleSaveComplaint = async (approveFlag?: boolean) => {
    if (!inv) return;
    setSaving(true);
    setSaveMsg(null);
    const nextApproved = approveFlag !== undefined ? approveFlag : approved;
    try {
      await api.updateComplaint(inv.id, {
        subject,
        recipient_office: recipient,
        body_text: bodyText,
        consumer_approved: nextApproved,
      });
      setApproved(nextApproved);
      setSaveMsg(
        nextApproved
          ? "Complaint approved by consumer and saved to PDF Evidence Report."
          : "Draft changes saved."
      );
    } catch (err: any) {
      setSaveMsg(`Failed to save: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-20 text-center">
        <Loader2 className="mx-auto h-8 w-8 animate-spin text-brand-900" />
        <p className="mt-3 text-sm text-slate-600">Loading investigation evidence...</p>
      </div>
    );
  }

  if (error || !inv) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16">
        <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-800">
          {error || "Investigation not found."}
        </div>
        <Link href="/investigate" className="mt-4 inline-flex items-center gap-1.5 text-sm font-medium text-brand-900">
          <ArrowLeft className="h-4 w-4" /> Back to Investigate
        </Link>
      </div>
    );
  }

  const slabs = inv.calculation_trace?.calculation_breakdown?.slab_breakdown || [];
  const lineComparison = inv.calculation_trace?.billed_vs_expected?.line_comparison || [];
  const maxSlabAmt = Math.max(1, ...slabs.map((s) => Math.abs(s.amount_pkr)));

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8 space-y-8">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            href="/history"
            className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-brand-900"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> All Investigations
          </Link>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <VerdictBadge category={inv.result_category} />
            <span className="rounded-full border border-slate-200 bg-white px-2.5 py-0.5 text-xs font-medium text-slate-700">
              Confidence: {inv.confidence_level.toUpperCase()}
            </span>
            <span className="rounded-full border border-slate-200 bg-white px-2.5 py-0.5 font-mono text-xs text-slate-600">
              Agent: {inv.agent_mode}
            </span>
          </div>
          <h1 className="mt-3 text-2xl font-bold text-slate-900">
            {inv.disco} • {inv.billing_month_label || "Billing Audit"}
          </h1>
          <p className="mt-1 text-xs text-slate-500 font-mono">
            Case ID: {inv.id} | Category: {inv.consumer_category} | Ref:{" "}
            {inv.masked_reference_no || "N/A"}
          </p>
        </div>

        <a
          href={api.reportPdfUrl(inv.id)}
          className="inline-flex items-center gap-2 rounded-xl bg-brand-900 px-5 py-3 text-sm font-semibold text-white shadow-sm hover:bg-brand-800 transition"
        >
          <Download className="h-4 w-4" />
          Download PDF Evidence Report
        </a>
      </div>

      {inv.is_demo_calculation && (
        <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
          <Info className="h-4 w-4 shrink-0 mt-0.5" />
          <span>
            <strong>DEMO TARIFF DATA NOTICE:</strong> This audit used clearly labelled DEMO
            tariff tables for demonstration. Always confirm rates against official NEPRA/DISCO
            SRO notifications before filing an external legal dispute.
          </span>
        </div>
      )}

      {/* Financial Metrics Row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Printed Bill Payable</p>
          <p className="mt-2 font-mono text-2xl font-bold text-slate-900 tabular-nums">
            {inv.billed_total_pkr !== null ? `PKR ${inv.billed_total_pkr.toLocaleString("en-PK", { minimumFractionDigits: 2 })}` : "—"}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Deterministic Expected</p>
          <p className="mt-2 font-mono text-2xl font-bold text-emerald-800 tabular-nums">
            {inv.expected_total_pkr !== null ? `PKR ${inv.expected_total_pkr.toLocaleString("en-PK", { minimumFractionDigits: 2 })}` : "—"}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Variance (Billed − Expected)</p>
          <p
            className={`mt-2 font-mono text-2xl font-bold tabular-nums ${
              inv.difference_pkr !== null && Math.abs(inv.difference_pkr) > 15
                ? "text-red-700"
                : "text-slate-900"
            }`}
          >
            {inv.difference_pkr !== null
              ? `${inv.difference_pkr >= 0 ? "+" : ""}PKR ${inv.difference_pkr.toLocaleString("en-PK", { minimumFractionDigits: 2 })}`
              : "—"}
          </p>
        </div>
      </div>

      {/* Plain Language Explanation */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-base font-bold text-slate-900">Investigation Explanation</h2>
        <p className="mt-3 text-sm text-slate-700 leading-relaxed whitespace-pre-line">
          {inv.plain_explanation}
        </p>

        {inv.limitations && inv.limitations.length > 0 && (
          <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-4">
            <h3 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-700">
              <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
              Confidence, Assumptions &amp; Limitations
            </h3>
            <ul className="mt-2 list-disc pl-5 space-y-1 text-xs text-slate-600">
              {inv.limitations.map((l, idx) => (
                <li key={idx}>{l}</li>
              ))}
            </ul>
          </div>
        )}
      </section>

      {/* Billed vs Expected Table + Slab Visualization */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <section className="lg:col-span-7 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">
            Line-by-Line Billed vs. Deterministic Expected
          </h2>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs text-slate-500">
                  <th className="py-2 pr-3 font-semibold">Component</th>
                  <th className="py-2 px-3 text-right font-semibold">Billed</th>
                  <th className="py-2 px-3 text-right font-semibold">Expected</th>
                  <th className="py-2 pl-3 text-right font-semibold">Diff</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {lineComparison.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="py-6 text-center text-xs text-slate-500">
                      Line-item breakdown unavailable due to missing bill parameters or tariff rule.
                    </td>
                  </tr>
                ) : (
                  lineComparison.map((row) => (
                    <tr key={row.component}>
                      <td className="py-2.5 pr-3 text-slate-800">{row.component}</td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-slate-700">
                        {row.billed_pkr !== null ? row.billed_pkr.toLocaleString("en-PK", { minimumFractionDigits: 2 }) : "—"}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-slate-900 font-medium">
                        {row.expected_pkr !== null ? row.expected_pkr.toLocaleString("en-PK", { minimumFractionDigits: 2 }) : "—"}
                      </td>
                      <td
                        className={`py-2.5 pl-3 text-right font-mono tabular-nums font-semibold ${
                          row.status === "overcharged"
                            ? "text-red-700"
                            : row.status === "undercharged"
                            ? "text-amber-700"
                            : "text-emerald-700"
                        }`}
                      >
                        {row.difference_pkr !== null
                          ? `${row.difference_pkr >= 0 ? "+" : ""}${row.difference_pkr.toFixed(2)}`
                          : "—"}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section className="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">Deterministic Slab Breakdown</h2>
          {slabs.length === 0 ? (
            <p className="mt-4 text-xs text-slate-500">No slab breakdown generated.</p>
          ) : (
            <div className="mt-4 space-y-4">
              {slabs.map((s) => {
                const pct = Math.min(100, Math.max(6, (Math.abs(s.amount_pkr) / maxSlabAmt) * 100));
                return (
                  <div key={s.slab_label}>
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-slate-800">{s.slab_label}</span>
                      <span className="font-mono text-slate-700 tabular-nums">
                        {s.units_in_slab} kWh × {s.rate_per_unit_pkr.toFixed(2)} ={" "}
                        <strong>PKR {s.amount_pkr.toLocaleString("en-PK", { minimumFractionDigits: 2 })}</strong>
                      </span>
                    </div>
                    <div className="mt-1.5 h-2.5 w-full rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-brand-800"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      </div>

      {/* Regulatory Provenance & Agent Trace */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">
            Supporting Regulatory Sources
          </h2>
          {inv.supporting_sources.length === 0 ? (
            <p className="mt-3 text-xs text-slate-500">
              No verified regulatory document was linked for this billing period.
            </p>
          ) : (
            <div className="mt-4 space-y-3">
              {inv.supporting_sources.map((src, i) => (
                <div key={i} className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs space-y-1">
                  <p className="font-bold text-slate-900">{src.title}</p>
                  <p className="text-slate-600">
                    Rule: <span className="font-mono">{src.rule_code}</span> (v{src.version}) •
                    Effective: {src.effective_from} → {src.effective_to}
                  </p>
                  <p className="font-mono text-[11px] text-slate-500 break-all">
                    SHA-256: {src.sha256_hash}
                  </p>
                  {src.document_url && (
                    <a
                      href={src.document_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 pt-1 font-semibold text-brand-900 hover:underline"
                    >
                      Source URL <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">
            Agent Tool Execution Trace
          </h2>
          <div className="mt-4 space-y-2.5">
            {inv.agent_trace.map((step, i) => (
              <div
                key={i}
                className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono font-semibold text-brand-900">{step.step}</span>
                  <span className="font-mono text-[11px] text-slate-500">
                    {step.status || step.mode}
                  </span>
                </div>
                <p className="mt-1 text-slate-600">{step.summary || step.detail}</p>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Complaint Review & Approval */}
      {inv.complaint_draft && (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Consumer-Reviewed Complaint Draft
              </h2>
              <p className="text-xs text-slate-500">
                Edit as needed and approve before downloading. Bill Wakeel never submits
                complaints automatically without your consent.
              </p>
            </div>
            {approved ? (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1 text-xs font-semibold text-emerald-800">
                <CheckCircle2 className="h-3.5 w-3.5" />
                Consumer Approved
              </span>
            ) : (
              <span className="rounded-full bg-slate-100 border border-slate-200 px-3 py-1 text-xs font-medium text-slate-700">
                Pending Consumer Review
              </span>
            )}
          </div>

          <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-slate-700">Subject</label>
              <input
                type="text"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">
                Recipient Office
              </label>
              <input
                type="text"
                value={recipient}
                onChange={(e) => setRecipient(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="mt-4">
            <label className="block text-xs font-medium text-slate-700">
              Formal Complaint Letter
            </label>
            <textarea
              rows={11}
              value={bodyText}
              onChange={(e) => setBodyText(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 p-3.5 font-mono text-xs leading-relaxed text-slate-800"
            />
          </div>

          {saveMsg && (
            <p className="mt-3 text-xs font-medium text-brand-900">{saveMsg}</p>
          )}

          <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                disabled={saving}
                onClick={() => handleSaveComplaint()}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                <Save className="h-3.5 w-3.5" />
                Save Edits
              </button>
              <button
                type="button"
                disabled={saving}
                onClick={() => handleSaveComplaint(true)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-700 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-800"
              >
                <FileCheck2 className="h-3.5 w-3.5" />
                Approve Complaint Draft
              </button>
            </div>
            <a
              href={api.reportPdfUrl(inv.id)}
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand-900 hover:underline"
            >
              <Download className="h-3.5 w-3.5" />
              Export PDF with Approved Draft
            </a>
          </div>

          {/* Official Channels */}
          {inv.complaint_draft.official_channels && (
            <div className="mt-6 border-t border-slate-200 pt-5">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">
                Verified Official Submission Channels (Manual Consumer Submission)
              </h3>
              <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-3">
                {inv.complaint_draft.official_channels.map((ch, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs"
                  >
                    <p className="font-bold text-slate-900">{ch.channel_name}</p>
                    <p className="text-[11px] font-medium text-brand-900">{ch.level}</p>
                    <p className="mt-1.5 font-mono text-[11px] text-slate-700 break-words">
                      {ch.target}
                    </p>
                    <p className="mt-1.5 text-slate-600 leading-relaxed">{ch.notes}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
