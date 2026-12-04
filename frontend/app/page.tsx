import Link from "next/link";
import {
  ArrowRight,
  Calculator,
  CheckCircle2,
  FileSearch,
  FileText,
  Lock,
  Scale,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

const STEPS = [
  {
    step: "01",
    title: "Upload One Electricity Bill",
    desc: "Upload a PDF or photo of your electricity bill—even a single bill is enough. No hardware, sensors, or monthly photo logs required.",
    Icon: FileText,
  },
  {
    step: "02",
    title: "Explain Your Concern",
    desc: "Type or speak what looks unusual—like a sudden slab jump, unexpected Fuel Price Adjustment (FPA), or unfamiliar surcharge.",
    Icon: Sparkles,
  },
  {
    step: "03",
    title: "Deterministic Rule Audit",
    desc: "Our Bill Investigation Agent retrieves period-accurate verified rules and runs an exact Python calculation engine—never LLM guesswork.",
    Icon: Calculator,
  },
  {
    step: "04",
    title: "Evidence Report & Complaint",
    desc: "Review a clear line-by-line comparison, approve a tailored formal complaint, and download a PDF evidence report for DISCO or NEPRA.",
    Icon: FileSearch,
  },
];

const OUTCOMES = [
  "Confirmed calculation discrepancy",
  "Potential tariff or regulatory issue",
  "Unusual charge requiring verification",
  "Consistent with verified rules",
  "Insufficient information",
  "Possible meter or reading issue",
];

export default function HomePage() {
  return (
    <div>
      {/* Hero */}
      <section className="border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8 lg:py-24">
          <div className="grid grid-cols-1 gap-12 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-7">
              <div className="inline-flex items-center gap-2 rounded-full border border-brand-100 bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-900">
                <Scale className="h-3.5 w-3.5" />
                Consumer Billing Transparency for Pakistan
              </div>
              <h1 className="mt-5 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl leading-[1.12]">
                Understand your electricity bill.{" "}
                <span className="text-brand-900">Verify every rupee with evidence.</span>
              </h1>
              <p className="mt-5 max-w-2xl text-lg text-slate-600 leading-relaxed">
                Bill Wakeel pairs AI regulatory &amp; investigation agents with a strict
                deterministic calculation engine to audit Pakistani electricity bills
                against period-accurate tariff rules—and prepare evidence-backed complaints
                you review and approve.
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-4">
                <Link
                  href="/investigate"
                  className="inline-flex items-center gap-2 rounded-xl bg-brand-900 px-6 py-3.5 text-sm font-semibold text-white shadow-sm hover:bg-brand-800 transition"
                >
                  Investigate a Bill
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  href="/regulatory"
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-3.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition"
                >
                  Explore Regulatory Intel
                </Link>
              </div>

              <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-xs text-slate-500">
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-700" />
                  Single bill is enough
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-700" />
                  Zero LLM financial arithmetic
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-700" />
                  Works in Demo Mode without API keys
                </span>
              </div>
            </div>

            {/* Trust Architecture Preview Card */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-6 shadow-sm">
                <div className="flex items-center justify-between border-b border-slate-200 pb-4">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Sample Audit Preview (Demo)
                    </p>
                    <p className="mt-0.5 text-sm font-bold text-slate-900">
                      IESCO Domestic A-1(a) • 260 kWh
                    </p>
                  </div>
                  <span className="rounded-full bg-red-50 border border-red-200 px-2.5 py-1 text-[11px] font-semibold text-red-800">
                    Discrepancy Found
                  </span>
                </div>

                <div className="mt-4 space-y-3 text-sm">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-600">Printed Bill Payable</span>
                    <span className="font-mono font-semibold text-slate-900 tabular-nums">
                      PKR 10,225.60
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-600">Deterministic Expected</span>
                    <span className="font-mono font-semibold text-emerald-800 tabular-nums">
                      PKR 7,830.20
                    </span>
                  </div>
                  <div className="border-t border-slate-200 pt-3 flex items-center justify-between">
                    <span className="font-medium text-slate-900">Verified Variance</span>
                    <span className="font-mono font-bold text-red-700 tabular-nums">
                      +PKR 2,395.40
                    </span>
                  </div>
                </div>

                <div className="mt-5 rounded-xl bg-white border border-slate-200 p-3.5 text-xs text-slate-600 leading-relaxed">
                  <strong className="text-slate-900">Why it differed:</strong> Energy charges
                  were billed using a flat top-slab rate instead of progressive slab tiers
                  under the active DEMO schedule.
                </div>

                <Link
                  href="/investigate"
                  className="mt-5 block w-full rounded-lg border border-brand-900/20 bg-brand-50 py-2.5 text-center text-xs font-semibold text-brand-900 hover:bg-brand-100 transition"
                >
                  Run This Demo Scenario Live →
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            How Bill Wakeel Works
          </h2>
          <p className="mt-2 text-slate-600">
            Designed for ordinary consumers—no jargon, no spreadsheets, and full audit traceability.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((item) => {
            const Icon = item.Icon;
            return (
              <div
                key={item.step}
                className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
              >
                <div className="flex items-center justify-between">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-900">
                    <Icon className="h-5 w-5" />
                  </div>
                  <span className="font-mono text-xs font-semibold text-slate-400">
                    {item.step}
                  </span>
                </div>
                <h3 className="mt-4 text-base font-bold text-slate-900">{item.title}</h3>
                <p className="mt-2 text-sm text-slate-600 leading-relaxed">{item.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Two AI Agents + Trust */}
      <section className="border-y border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-6">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-900 text-white">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-lg font-bold text-slate-900">
                1. Regulatory Intelligence Agent
              </h3>
              <p className="mt-2 text-sm text-slate-600 leading-relaxed">
                Monitors configured official portals (starting with IESCO &amp; NEPRA),
                hashes source notices, preserves historical tariff versions by effective
                date, and flags uncertain or conflicting rules for human admin review.
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-6">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-900 text-white">
                <Calculator className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-lg font-bold text-slate-900">
                2. Bill Investigation Agent
              </h3>
              <p className="mt-2 text-sm text-slate-600 leading-relaxed">
                Extracts fields via PyMuPDF / OCR / Vision, invokes structured backend
                tools to run the deterministic Python calculation engine, explains every
                charge in plain language, and prepares reviewable complaint letters.
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-6">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-900 text-white">
                <Lock className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-lg font-bold text-slate-900">
                Honest Uncertainty &amp; Privacy
              </h3>
              <p className="mt-2 text-sm text-slate-600 leading-relaxed">
                Bill Wakeel never invents tariff figures, never blames meter tampering from
                paper alone, masks consumer reference numbers in summaries, and stores
                uploaded bills privately outside public directories.
              </p>
            </div>
          </div>

          <div className="mt-10 rounded-2xl border border-slate-200 bg-slate-50 p-6">
            <h4 className="text-sm font-bold text-slate-900">
              Six Honest Investigation Outcomes
            </h4>
            <p className="mt-1 text-xs text-slate-600">
              Not every high bill is an overcharge. Every case is classified transparently:
            </p>
            <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
              {OUTCOMES.map((o) => (
                <div
                  key={o}
                  className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-medium text-slate-800"
                >
                  <CheckCircle2 className="h-4 w-4 text-brand-900 shrink-0" />
                  {o}
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Bottom CTA */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="rounded-2xl bg-brand-900 px-6 py-12 text-center text-white shadow-sm sm:px-12">
          <h2 className="text-2xl font-bold sm:text-3xl">
            Ready to verify your electricity bill?
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-sm text-brand-100 leading-relaxed">
            Upload a PDF or image of your bill, or run one of our clearly labelled DEMO
            IESCO scenarios to inspect the deterministic breakdown and PDF evidence report.
          </p>
          <div className="mt-7 flex justify-center gap-4">
            <Link
              href="/investigate"
              className="inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3 text-sm font-semibold text-brand-900 hover:bg-brand-50 transition"
            >
              Start Investigation
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
