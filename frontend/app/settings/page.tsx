"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, KeyRound, Server, Settings2 } from "lucide-react";
import { api } from "@/services/api";
import type { SystemStatus } from "@/types";

export default function SettingsPage() {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [defaultDisco, setDefaultDisco] = useState("IESCO");
  const [savedNotice, setSavedNotice] = useState(false);

  useEffect(() => {
    api.getSystemStatus().then(setStatus).catch(() => {});
    const saved = localStorage.getItem("bw_default_disco");
    if (saved) setDefaultDisco(saved);
  }, []);

  const savePrefs = () => {
    localStorage.setItem("bw_default_disco", defaultDisco);
    setSavedNotice(true);
    setTimeout(() => setSavedNotice(false), 2500);
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:px-8 space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Profile &amp; System Configuration</h1>
        <p className="mt-1 text-sm text-slate-600">
          Inspect live backend integration status, configure consumer defaults, and view
          instructions for enabling Gemini API or PostgreSQL.
        </p>
      </div>

      {/* System Integration Diagnostics */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
        <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <Server className="h-4 w-4 text-brand-900" />
          Live Backend &amp; AI Integration Status
        </h2>
        {!status ? (
          <p className="text-xs text-slate-500">Connecting to backend status endpoint...</p>
        ) : (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 text-xs">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
              <p className="text-slate-500">Gemini AI Agent Mode</p>
              <p className="mt-1 font-mono font-bold text-slate-900">
                {status.gemini_configured ? "gemini_tools (Live API)" : "demo_fallback (Key Not Set)"}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
              <p className="text-slate-500">Database Engine</p>
              <p className="mt-1 font-mono font-bold text-slate-900">
                {status.database_dialect.toUpperCase()}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
              <p className="text-slate-500">Document Storage Backend</p>
              <p className="mt-1 font-mono font-bold text-slate-900">
                {status.storage_backend} (private)
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
              <p className="text-slate-500">Local Tesseract OCR</p>
              <p className="mt-1 font-mono font-bold text-slate-900">
                {status.ocr_tesseract_available ? "Available" : "Not Installed (PyMuPDF + Vision active)"}
              </p>
            </div>
          </div>
        )}
      </section>

      {/* Consumer Preferences */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
        <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <Settings2 className="h-4 w-4 text-brand-900" />
          Consumer Defaults
        </h2>
        <div className="max-w-xs">
          <label className="block text-xs font-medium text-slate-700">
            Preferred Electricity DISCO
          </label>
          <select
            value={defaultDisco}
            onChange={(e) => setDefaultDisco(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="IESCO">IESCO (Islamabad / Rawalpindi)</option>
            <option value="LESCO">LESCO</option>
            <option value="MEPCO">MEPCO</option>
          </select>
        </div>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={savePrefs}
            className="rounded-lg bg-brand-900 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-800"
          >
            Save Preferences
          </button>
          {savedNotice && (
            <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700">
              <CheckCircle2 className="h-4 w-4" /> Saved
            </span>
          )}
        </div>
      </section>

      {/* Adding API Key Instructions */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-3">
        <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <KeyRound className="h-4 w-4 text-brand-900" />
          Enabling Live Gemini API Later
        </h2>
        <p className="text-xs text-slate-600 leading-relaxed">
          Bill Wakeel never stores secrets in code. When you are ready to enable live
          Gemini multimodal bill extraction and tool-calling explanations:
        </p>
        <pre className="overflow-x-auto rounded-xl bg-slate-900 p-4 font-mono text-xs text-slate-100">
{`# Copy .env.example to .env at the repository root
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash

# Optional PostgreSQL connection (defaults to local SQLite if omitted)
DATABASE_URL=postgresql://user:password@localhost:5432/bill_wakeel`}
        </pre>
      </section>
    </div>
  );
}
