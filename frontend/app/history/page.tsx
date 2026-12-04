"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Download, ExternalLink, FileSearch } from "lucide-react";
import { api } from "@/services/api";
import type { Investigation } from "@/types";
import { VerdictBadge } from "@/components/VerdictBadge";

export default function HistoryPage() {
  const [items, setItems] = useState<Investigation[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("all");

  useEffect(() => {
    api
      .listInvestigations()
      .then(setItems)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const filtered =
    filter === "all" ? items : items.filter((i) => i.result_category === filter);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Investigation History</h1>
          <p className="mt-1 text-sm text-slate-600">
            Complete audit archive of investigated electricity bills and downloadable reports.
          </p>
        </div>

        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700"
        >
          <option value="all">All Outcomes</option>
          <option value="confirmed_calculation_discrepancy">Confirmed Discrepancy</option>
          <option value="potential_tariff_or_regulatory_issue">Potential Tariff Issue</option>
          <option value="unusual_charge_requiring_verification">Unusual Charge</option>
          <option value="consistent_with_verified_rules">Consistent with Rules</option>
          <option value="possible_meter_or_reading_issue">Possible Meter Issue</option>
          <option value="insufficient_information">Insufficient Info</option>
        </select>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
        {loading ? (
          <p className="py-12 text-center text-sm text-slate-500">Loading investigations...</p>
        ) : filtered.length === 0 ? (
          <div className="py-16 text-center">
            <FileSearch className="mx-auto h-10 w-10 text-slate-300" />
            <p className="mt-3 text-sm font-medium text-slate-800">No matching investigations</p>
            <Link
              href="/investigate"
              className="mt-4 inline-flex rounded-lg bg-brand-900 px-4 py-2 text-xs font-semibold text-white"
            >
              Investigate a Bill
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs text-slate-500">
                <tr>
                  <th className="px-5 py-3 font-semibold">Bill / Period</th>
                  <th className="px-5 py-3 font-semibold">Verdict</th>
                  <th className="px-5 py-3 text-right font-semibold">Billed</th>
                  <th className="px-5 py-3 text-right font-semibold">Expected</th>
                  <th className="px-5 py-3 text-right font-semibold">Variance</th>
                  <th className="px-5 py-3 text-right font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50/60">
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-slate-900">
                        {item.disco} • {item.billing_month_label || "N/A"}
                      </p>
                      <p className="text-xs text-slate-500">
                        {item.consumer_category} • {new Date(item.created_at).toLocaleDateString()}
                      </p>
                    </td>
                    <td className="px-5 py-3.5">
                      <VerdictBadge category={item.result_category} />
                    </td>
                    <td className="px-5 py-3.5 text-right font-mono tabular-nums text-slate-700">
                      {item.billed_total_pkr !== null ? `PKR ${item.billed_total_pkr.toLocaleString("en-PK")}` : "—"}
                    </td>
                    <td className="px-5 py-3.5 text-right font-mono tabular-nums text-slate-900">
                      {item.expected_total_pkr !== null ? `PKR ${item.expected_total_pkr.toLocaleString("en-PK")}` : "—"}
                    </td>
                    <td className="px-5 py-3.5 text-right font-mono tabular-nums font-semibold">
                      {item.difference_pkr !== null
                        ? `${item.difference_pkr >= 0 ? "+" : ""}${item.difference_pkr.toFixed(2)}`
                        : "—"}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <div className="inline-flex items-center gap-3">
                        <Link
                          href={`/investigations/${item.id}`}
                          className="inline-flex items-center gap-1 text-xs font-semibold text-brand-900 hover:underline"
                        >
                          View <ExternalLink className="h-3 w-3" />
                        </Link>
                        <a
                          href={api.reportPdfUrl(item.id)}
                          className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-slate-900"
                        >
                          <Download className="h-3.5 w-3.5" /> PDF
                        </a>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
