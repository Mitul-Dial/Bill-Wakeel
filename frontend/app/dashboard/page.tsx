"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, FileSearch, PlusCircle, ShieldCheck } from "lucide-react";
import { api } from "@/services/api";
import type { Investigation, OverviewMetrics } from "@/types";
import { VerdictBadge } from "@/components/VerdictBadge";

export default function DashboardPage() {
  const [metrics, setMetrics] = useState<OverviewMetrics | null>(null);
  const [recent, setRecent] = useState<Investigation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.getOverviewMetrics(), api.listInvestigations()])
      .then(([m, list]) => {
        setMetrics(m);
        setRecent(list.slice(0, 5));
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Consumer Dashboard</h1>
          <p className="mt-1 text-sm text-slate-600">
            Start a new electricity bill investigation or review past audits and PDF reports.
          </p>
        </div>
        <Link
          href="/investigate"
          className="inline-flex items-center gap-2 rounded-xl bg-brand-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-800 transition"
        >
          <PlusCircle className="h-4 w-4" />
          New Bill Investigation
        </Link>
      </div>

      {/* Metrics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Investigations Completed</p>
          <p className="mt-2 font-mono text-2xl font-bold text-slate-900">
            {metrics?.total_investigations ?? "—"}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Verified Tariff Rules</p>
          <p className="mt-2 font-mono text-2xl font-bold text-emerald-800">
            {metrics?.verified_rules ?? "—"}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Monitored Official Sources</p>
          <p className="mt-2 font-mono text-2xl font-bold text-slate-900">
            {metrics?.monitored_sources ?? "—"}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Rules Pending Admin Review</p>
          <p className="mt-2 font-mono text-2xl font-bold text-amber-700">
            {metrics?.pending_review_rules ?? "—"}
          </p>
        </div>
      </div>

      {/* Recent Investigations */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-slate-900">Recent Investigations</h2>
          <Link href="/history" className="text-xs font-semibold text-brand-900 hover:underline">
            View Full History →
          </Link>
        </div>

        {loading ? (
          <p className="py-10 text-center text-sm text-slate-500">Loading recent cases...</p>
        ) : recent.length === 0 ? (
          <div className="py-12 text-center">
            <FileSearch className="mx-auto h-10 w-10 text-slate-300" />
            <p className="mt-3 text-sm font-medium text-slate-800">No investigations yet</p>
            <p className="mt-1 text-xs text-slate-500">
              Upload your first bill or run a Demo Bill scenario to inspect deterministic results.
            </p>
            <Link
              href="/investigate"
              className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-brand-900 px-4 py-2 text-xs font-semibold text-white"
            >
              Start Now <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        ) : (
          <div className="mt-4 divide-y divide-slate-100">
            {recent.map((item) => (
              <Link
                key={item.id}
                href={`/investigations/${item.id}`}
                className="flex flex-wrap items-center justify-between gap-4 py-4 hover:bg-slate-50/70 rounded-lg px-2 transition"
              >
                <div>
                  <div className="flex items-center gap-2.5">
                    <span className="text-sm font-bold text-slate-900">
                      {item.disco} • {item.billing_month_label || "Audit"}
                    </span>
                    <VerdictBadge category={item.result_category} />
                  </div>
                  <p className="mt-1 text-xs text-slate-500 line-clamp-1">
                    {item.consumer_complaint_text || item.summary_headline}
                  </p>
                </div>
                <div className="text-right font-mono text-xs">
                  <p className="font-semibold text-slate-900">
                    {item.billed_total_pkr !== null
                      ? `PKR ${item.billed_total_pkr.toLocaleString("en-PK")}`
                      : "—"}
                  </p>
                  <p className="text-slate-500">
                    {new Date(item.created_at).toLocaleDateString()}
                  </p>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>

      <div className="rounded-2xl border border-slate-200 bg-brand-50/60 p-5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <ShieldCheck className="h-6 w-6 text-brand-900 shrink-0" />
          <div className="text-xs text-slate-700">
            <strong className="text-slate-900">Regulatory Knowledge Base Governance:</strong>{" "}
            Only verified tariff rules are eligible for consumer bill audits. Unverified or
            conflicted extractions remain isolated in the Admin Review Queue.
          </div>
        </div>
        <Link href="/regulatory" className="text-xs font-semibold text-brand-900 hover:underline">
          Inspect Regulatory Rules →
        </Link>
      </div>
    </div>
  );
}
