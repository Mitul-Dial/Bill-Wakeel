"use client";

import { useEffect, useState } from "react";
import {
  Activity,
  Check,
  Loader2,
  Plus,
  RefreshCw,
  ShieldAlert,
  X,
} from "lucide-react";
import { api } from "@/services/api";
import type { ActivityLog, RegulatorySource, TariffRule } from "@/types";

export default function AdminReviewPage() {
  const [rules, setRules] = useState<TariffRule[]>([]);
  const [sources, setSources] = useState<RegulatorySource[]>([]);
  const [logs, setLogs] = useState<ActivityLog[]>([]);
  const [reviewerName, setReviewerName] = useState("Lead Reviewer");
  const [reviewNotes, setReviewNotes] = useState<Record<string, string>>({});
  const [scanning, setScanning] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Add source form
  const [newName, setNewName] = useState("");
  const [newAuthority, setNewAuthority] = useState("NEPRA");
  const [newUrl, setNewUrl] = useState("");

  const loadAll = async () => {
    try {
      const [r, s, l] = await Promise.all([
        api.getTariffRules(),
        api.getRegulatorySources(),
        api.getActivityLogs(),
      ]);
      setRules(r);
      setSources(s);
      setLogs(l);
    } catch (err: any) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleReview = async (
    ruleId: string,
    decision: "approve" | "reject" | "mark_conflicted"
  ) => {
    setError(null);
    setMessage(null);
    try {
      await api.reviewRule(ruleId, {
        decision,
        reviewer_name: reviewerName || "Admin Reviewer",
        notes: reviewNotes[ruleId] || undefined,
      });
      setMessage(`Rule updated (${decision}).`);
      await loadAll();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleScanAll = async () => {
    setScanning(true);
    setError(null);
    setMessage(null);
    try {
      const res: any = await api.scanAllSources();
      setMessage(`Completed live source scan across ${res.scanned} enabled source(s).`);
      await loadAll();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setScanning(false);
    }
  };

  const handleAddSource = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newName || !newUrl) return;
    setError(null);
    try {
      await api.createSource({
        name: newName,
        authority: newAuthority,
        disco_scope: "IESCO",
        utility_type: "electricity",
        source_url: newUrl,
      });
      setNewName("");
      setNewUrl("");
      setMessage("Monitored source added.");
      await loadAll();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const reviewQueue = rules.filter(
    (r) => r.verification_status === "pending_review" || r.verification_status === "conflicted"
  );

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-900 px-3 py-1 text-[11px] font-semibold text-white">
            <ShieldAlert className="h-3.5 w-3.5" />
            Administrative Governance Console
          </span>
          <h1 className="mt-2 text-2xl font-bold text-slate-900">
            Regulatory Rule Review &amp; Source Operations
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Approve or reject candidate tariff extractions, resolve effective-date conflicts,
            manage monitored sources, and audit system activity.
          </p>
        </div>

        <button
          type="button"
          onClick={handleScanAll}
          disabled={scanning}
          className="inline-flex items-center gap-2 rounded-xl bg-brand-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-brand-800 disabled:opacity-60 transition"
        >
          {scanning ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
          Run Regulatory Source Scan Now
        </button>
      </div>

      {message && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-xs font-medium text-emerald-900">
          {message}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-3.5 text-xs font-medium text-red-900">
          {error}
        </div>
      )}

      {/* Pending & Conflicted Rule Queue */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-bold text-slate-900">
            Pending Review &amp; Conflict Queue ({reviewQueue.length})
          </h2>
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-500">Reviewer:</span>
            <input
              type="text"
              value={reviewerName}
              onChange={(e) => setReviewerName(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs"
            />
          </div>
        </div>

        {reviewQueue.length === 0 ? (
          <p className="py-6 text-center text-xs text-slate-500">
            All extracted rules have been reviewed.
          </p>
        ) : (
          <div className="space-y-4">
            {reviewQueue.map((rule) => (
              <div
                key={rule.id}
                className="rounded-xl border border-amber-200 bg-amber-50/40 p-4 space-y-3"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-slate-900">
                        {rule.rule_code}
                      </span>
                      <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-900">
                        {rule.verification_status}
                      </span>
                    </div>
                    <p className="mt-1 text-sm font-bold text-slate-900">{rule.title}</p>
                    <p className="text-xs text-slate-600">
                      Effective: {rule.effective_from} • FPA: {rule.fpa_rate_per_unit} PKR • QTA:{" "}
                      {rule.qtr_rate_per_unit} PKR
                    </p>
                    {rule.conflict_notes && (
                      <p className="mt-1.5 text-xs text-red-700 font-medium">
                        {rule.conflict_notes}
                      </p>
                    )}
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  <input
                    type="text"
                    placeholder="Add review or conflict resolution note (required to override overlap)..."
                    value={reviewNotes[rule.id] || ""}
                    onChange={(e) =>
                      setReviewNotes({ ...reviewNotes, [rule.id]: e.target.value })
                    }
                    className="flex-1 min-w-[240px] rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => handleReview(rule.id, "approve")}
                    className="inline-flex items-center gap-1 rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800"
                  >
                    <Check className="h-3.5 w-3.5" /> Approve
                  </button>
                  <button
                    type="button"
                    onClick={() => handleReview(rule.id, "reject")}
                    className="inline-flex items-center gap-1 rounded-lg border border-red-300 bg-white px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-50"
                  >
                    <X className="h-3.5 w-3.5" /> Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Source Management & Activity Log */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <h2 className="text-base font-bold text-slate-900">Manage Monitored Sources</h2>
          <form onSubmit={handleAddSource} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <input
              type="text"
              placeholder="Source Name"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
            <input
              type="text"
              placeholder="Authority (IESCO/NEPRA)"
              value={newAuthority}
              onChange={(e) => setNewAuthority(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
            <input
              type="url"
              placeholder="https://..."
              value={newUrl}
              onChange={(e) => setNewUrl(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
            <button
              type="submit"
              className="sm:col-span-3 inline-flex items-center justify-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              <Plus className="h-3.5 w-3.5" /> Add Monitored Source
            </button>
          </form>

          <div className="divide-y divide-slate-100">
            {sources.map((s) => (
              <div key={s.id} className="py-3 flex items-center justify-between text-xs">
                <div>
                  <p className="font-semibold text-slate-900">{s.name}</p>
                  <p className="font-mono text-[11px] text-slate-500">{s.source_url}</p>
                </div>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-medium text-slate-700">
                  {s.status}
                </span>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Activity className="h-4 w-4 text-brand-900" />
            Recent System Activity Log
          </h2>
          <div className="max-h-96 overflow-y-auto divide-y divide-slate-100">
            {logs.map((log) => (
              <div key={log.id} className="py-2.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-semibold text-brand-900">{log.action}</span>
                  <span className="text-[11px] text-slate-400">
                    {new Date(log.created_at).toLocaleString()}
                  </span>
                </div>
                <p className="text-slate-600">
                  Actor: <span className="font-mono">{log.actor}</span> • Entity: {log.entity_type}
                </p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
