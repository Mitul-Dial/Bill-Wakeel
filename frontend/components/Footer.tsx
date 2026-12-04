import Link from "next/link";
import { Scale } from "lucide-react";

export function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white mt-16">
      <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-8 md:grid-cols-4">
          <div className="md:col-span-2">
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-900 text-white">
                <Scale className="h-4 w-4" />
              </div>
              <span className="font-bold text-slate-900">Bill Wakeel</span>
            </div>
            <p className="mt-3 max-w-md text-sm text-slate-600 leading-relaxed">
              Consumer-first electricity bill verification and regulatory transparency
              platform built for Pakistan. Financial calculations are performed strictly
              by a deterministic Python engine—never guessed by an LLM.
            </p>
            <p className="mt-2 text-xs text-slate-500">
              DevFest Pakistan 2026 Buildathon — &ldquo;Agents of Change&rdquo;
            </p>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-900">
              Consumer Tools
            </h3>
            <ul className="mt-3 space-y-2 text-sm text-slate-600">
              <li><Link href="/investigate" className="hover:text-brand-900">Investigate a Bill</Link></li>
              <li><Link href="/dashboard" className="hover:text-brand-900">Consumer Dashboard</Link></li>
              <li><Link href="/history" className="hover:text-brand-900">Investigation History</Link></li>
              <li><Link href="/settings" className="hover:text-brand-900">Profile &amp; System Config</Link></li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-900">
              Governance &amp; Trust
            </h3>
            <ul className="mt-3 space-y-2 text-sm text-slate-600">
              <li><Link href="/regulatory" className="hover:text-brand-900">Regulatory Intelligence</Link></li>
              <li><Link href="/admin" className="hover:text-brand-900">Admin Review Queue</Link></li>
              <li>
                <a
                  href="https://cms.nepra.org.pk"
                  target="_blank"
                  rel="noreferrer"
                  className="hover:text-brand-900"
                >
                  NEPRA Complaint Portal
                </a>
              </li>
              <li>
                <a
                  href="https://iesco.com.pk"
                  target="_blank"
                  rel="noreferrer"
                  className="hover:text-brand-900"
                >
                  IESCO Official Portal
                </a>
              </li>
            </ul>
          </div>
        </div>
        <div className="mt-8 border-t border-slate-100 pt-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2 text-xs text-slate-500">
          <span>Demo tariff tables are explicitly labelled. Always verify final figures against official NEPRA SROs.</span>
          <span>Bill Wakeel does not auto-submit complaints without consumer approval.</span>
        </div>
      </div>
    </footer>
  );
}
