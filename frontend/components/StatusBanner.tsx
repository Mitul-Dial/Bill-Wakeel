"use client";

import { useEffect, useState } from "react";
import { Info } from "lucide-react";
import { api } from "@/services/api";
import type { SystemStatus } from "@/types";

export function StatusBanner() {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getSystemStatus()
      .then(setStatus)
      .catch((err) => setError(err.message));
  }, []);

  if (error) {
    return (
      <div className="border-b border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900">
        <div className="mx-auto max-w-7xl flex items-center gap-2">
          <Info className="h-4 w-4 shrink-0" />
          <span>
            Backend API is currently unreachable ({error}). Start FastAPI on{" "}
            <code className="font-mono">http://localhost:8000</code> to run live investigations.
          </span>
        </div>
      </div>
    );
  }

  if (!status || status.gemini_configured) return null;

  return (
    <div className="border-b border-slate-200 bg-slate-100 px-4 py-2 text-xs text-slate-700">
      <div className="mx-auto max-w-7xl flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Info className="h-4 w-4 text-brand-900 shrink-0" />
          <span>
            <strong>Demo Fallback Mode Active:</strong> <code className="font-mono">GEMINI_API_KEY</code> is not set.
            Deterministic tariff calculation, PDF extraction, and report generation remain fully operational.
          </span>
        </div>
        <span className="font-mono text-[11px] text-slate-500">
          DB: {status.database_dialect.toUpperCase()}
        </span>
      </div>
    </div>
  );
}
