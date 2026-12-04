"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  ExternalLink,
  FileText,
  Globe,
} from "lucide-react";
import { api } from "@/services/api";
import type { RegulatoryDocument, RegulatorySource, TariffRule } from "@/types";

const VERIFICATION_BADGE: Record<string, string> = {
  verified: "bg-emerald-50 text-emerald-800 border-emerald-200",
  pending_review: "bg-amber-50 text-amber-800 border-amber-200",
  conflicted: "bg-red-50 text-red-800 border-red-200",
  rejected: "bg-slate-100 text-slate-600 border-slate-300",
};

export default function RegulatoryDashboardPage() {
  const [sources, setSources] = useState<RegulatorySource[]>([]);
  const [docs, setDocs] = useState<RegulatoryDocument[]>([]);
  const [rules, setRules] = useState<TariffRule[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.getRegulatorySources(),
      api.getRegulatoryDocuments(),
      api.getTariffRules(),
    ])
      .then(([s, d, r]) => {
        setSources(s);
        setDocs(d);
        setRules(r);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const alerts = rules.filter(
    (r) => r.verification_status === "conflicted" || r.verification_status === "pending_review"
  );

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Regulatory Intelligence Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Versioned tariff knowledge base, monitored official sources (IESCO &amp; NEPRA),
            SHA-256 document provenance, and conflict alerts.
          </p>
        </div>
        <Link
          href="/admin"
          className="rounded-xl border border-brand-900/30 bg-brand-50 px-4 py-2 text-xs font-semibold text-brand-900 hover:bg-brand-100 transition"
        >
          Open Admin Review Queue →
        </Link>
      </div>

      {/* Conflict / Pending Alerts */}
      {alerts.length > 0 && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 p-5">
          <div className="flex items-center gap-2 text-sm font-bold text-amber-900">
            <AlertTriangle className="h-4 w-4" />
            {alerts.length} Unverified or Conflicting Tariff Rule(s) Isolated from Consumer Calculations
          </div>
          <p className="mt-1 text-xs text-amber-800">
            Bill Wakeel never auto-activates uncertain or overlapping extractions. Review them in the Admin Review Queue.
          </p>
        </div>
      )}

      {/* Monitored Sources */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-base font-bold text-slate-900">Monitored Official Sources</h2>
        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-3">
          {sources.map((src) => (
            <div key={src.id} className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs">
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 font-bold text-slate-900">
                  <Globe className="h-3.5 w-3.5 text-brand-900" />
                  {src.authority}
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                    src.status === "active"
                      ? "bg-emerald-50 text-emerald-800"
                      : src.status === "planned"
                      ? "bg-slate-200 text-slate-700"
                      : "bg-amber-50 text-amber-800"
                  }`}
                >
                  {src.status}
                </span>
              </div>
              <p className="mt-1.5 font-semibold text-slate-800">{src.name}</p>
              <p className="mt-1 text-slate-600">{src.notes}</p>
              {src.last_check_result && (
                <p className="mt-2 text-[11px] text-slate-500">{src.last_check_result}</p>
              )}
              <a
                href={src.source_url}
                target="_blank"
                rel="noreferrer"
                className="mt-2 inline-flex items-center gap-1 font-semibold text-brand-900 hover:underline"
              >
                {src.source_url} <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          ))}
        </div>
      </section>

      {/* Versioned Tariff Rules */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-base font-bold text-slate-900">
          Extracted &amp; Versioned Tariff Rules
        </h2>
        {loading ? (
          <p className="py-8 text-center text-sm text-slate-500">Loading tariff rules...</p>
        ) : (
          <div className="mt-4 space-y-4">
            {rules.map((rule) => (
              <div
                key={rule.id}
                className="rounded-xl border border-slate-200 p-4 hover:border-slate-300 transition"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-brand-900">
                        {rule.rule_code} (v{rule.version})
                      </span>
                      <span
                        className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                          VERIFICATION_BADGE[rule.verification_status] ||
                          "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {rule.verification_status}
                      </span>
                      <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-700">
                        {rule.lifecycle_status}
                      </span>
                      {rule.is_demo_data && (
                        <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-900">
                          DEMO DATA
                        </span>
                      )}
                    </div>
                    <h3 className="mt-1.5 text-sm font-bold text-slate-900">{rule.title}</h3>
                    <p className="mt-1 text-xs text-slate-600">
                      DISCO: <strong>{rule.disco}</strong> • Category:{" "}
                      <span className="font-mono">{rule.consumer_category}</span> • Effective:{" "}
                      <span className="font-mono">
                        {rule.effective_from} → {rule.effective_to || "Present"}
                      </span>
                    </p>
                  </div>

                  <div className="text-right font-mono text-xs text-slate-700">
                    <p>Fixed: PKR {rule.fixed_charge_pkr}</p>
                    <p>
                      FPA: {rule.fpa_rate_per_unit} | QTA: {rule.qtr_rate_per_unit}
                    </p>
                    <p>
                      ED: {rule.electricity_duty_pct}% | GST: {rule.gst_pct}%
                    </p>
                  </div>
                </div>

                {rule.conflict_notes && (
                  <p className="mt-2.5 rounded-lg bg-amber-50 border border-amber-200 px-3 py-2 text-xs text-amber-900">
                    {rule.conflict_notes}
                  </p>
                )}

                {rule.slabs.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {rule.slabs.map((s, idx) => (
                      <span
                        key={idx}
                        className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 font-mono text-[11px] text-slate-700"
                      >
                        {s.slab_label}: {s.rate_per_unit_pkr.toFixed(2)} PKR
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Collected Documents */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-base font-bold text-slate-900">
          Collected Regulatory Documents &amp; Provenance
        </h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 text-slate-500">
              <tr>
                <th className="py-2.5 pr-3 font-semibold">Document</th>
                <th className="py-2.5 px-3 font-semibold">Status</th>
                <th className="py-2.5 px-3 font-semibold">Effective Window</th>
                <th className="py-2.5 pl-3 font-semibold">SHA-256 Digest</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {docs.map((doc) => (
                <tr key={doc.id}>
                  <td className="py-3 pr-3">
                    <div className="flex items-start gap-2">
                      <FileText className="h-4 w-4 text-brand-900 shrink-0 mt-0.5" />
                      <div>
                        <p className="font-semibold text-slate-900">{doc.title}</p>
                        <p className="text-slate-500">{doc.extracted_summary}</p>
                      </div>
                    </div>
                  </td>
                  <td className="py-3 px-3">
                    <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 font-medium text-slate-700">
                      {doc.processing_status === "processed" ? (
                        <CheckCircle2 className="h-3 w-3 text-emerald-700" />
                      ) : (
                        <Clock className="h-3 w-3 text-amber-600" />
                      )}
                      {doc.processing_status}
                    </span>
                  </td>
                  <td className="py-3 px-3 font-mono text-slate-600">
                    {doc.effective_from || "—"} → {doc.effective_to || "Open"}
                  </td>
                  <td className="py-3 pl-3 font-mono text-[11px] text-slate-500">
                    {doc.sha256_hash.slice(0, 18)}…
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
