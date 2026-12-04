"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  CheckCircle2,
  Download,
  FileUp,
  Loader2,
  Play,
  SlidersHorizontal,
} from "lucide-react";
import { api } from "@/services/api";
import type { BillUploadResult, DemoBillScenario } from "@/types";
import { VoiceInputButton } from "@/components/VoiceInputButton";

export default function InvestigatePage() {
  const router = useRouter();
  const [demoBills, setDemoBills] = useState<DemoBillScenario[]>([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadResult, setUploadResult] = useState<BillUploadResult | null>(null);
  const [selectedDemoId, setSelectedDemoId] = useState<string | null>(null);
  const [complaintText, setComplaintText] = useState("");
  const [inputChannel, setInputChannel] = useState<"text" | "voice">("text");

  // Editable bill fields (pre-populated from extraction or demo scenario)
  const [showEditor, setShowEditor] = useState(false);
  const [fields, setFields] = useState<Record<string, any>>({
    disco: "IESCO",
    consumer_category: "domestic_unprotected",
    billing_month_label: "Sep 2026",
    billing_period_start: "2026-09-01",
    billing_period_end: "2026-09-30",
    units_consumed: "",
    billed_energy_charges_pkr: "",
    billed_fixed_charges_pkr: "",
    billed_fpa_pkr: "",
    billed_qtr_pkr: "",
    billed_electricity_duty_pkr: "",
    billed_gst_pkr: "",
    billed_tv_fee_pkr: "",
    billed_other_charges_pkr: "",
    billed_arrears_pkr: "",
    billed_total_pkr: "",
  });

  const [uploading, setUploading] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getDemoBills().then(setDemoBills).catch(() => {});
  }, []);

  const applyExtractedFields = (incoming: Record<string, any>) => {
    setFields((prev) => {
      const next = { ...prev };
      for (const [k, v] of Object.entries(incoming)) {
        if (v !== null && v !== undefined) next[k] = v;
      }
      return next;
    });
  };

  const handleFileChange = async (file: File | null) => {
    if (!file) return;
    setError(null);
    setSelectedDemoId(null);
    setSelectedFile(file);
    setUploading(true);
    try {
      const res = await api.uploadBill(file);
      setUploadResult(res);
      if (Object.keys(res.extracted_fields).length > 0) {
        applyExtractedFields(res.extracted_fields);
      }
      if (res.extraction_method === "manual_entry_required") {
        setShowEditor(true);
      }
    } catch (err: any) {
      setError(err.message || "Failed to upload and extract bill.");
    } finally {
      setUploading(false);
    }
  };

  const handleSelectDemo = (demo: DemoBillScenario) => {
    setError(null);
    setSelectedFile(null);
    setUploadResult(null);
    setSelectedDemoId(demo.id);
    setComplaintText(demo.default_complaint);
    applyExtractedFields(demo.fields);
    setShowEditor(true);
  };

  const handleRunInvestigation = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!uploadResult && !selectedDemoId && !fields.units_consumed) {
      setError("Upload a bill PDF/image, choose a Demo Bill scenario, or enter bill details.");
      return;
    }

    setRunning(true);
    try {
      // Build numeric override fields only for filled values
      const override: Record<string, any> = {};
      const numericKeys = new Set([
        "units_consumed",
        "peak_units",
        "offpeak_units",
        "previous_reading",
        "current_reading",
        "previous_6_month_avg_units",
        "billed_energy_charges_pkr",
        "billed_fixed_charges_pkr",
        "billed_fpa_pkr",
        "billed_qtr_pkr",
        "billed_electricity_duty_pkr",
        "billed_gst_pkr",
        "billed_tv_fee_pkr",
        "billed_other_charges_pkr",
        "billed_arrears_pkr",
        "billed_total_pkr",
      ]);

      for (const [k, v] of Object.entries(fields)) {
        if (v === "" || v === null || v === undefined) continue;
        override[k] = numericKeys.has(k) ? Number(v) : v;
      }

      const inv = await api.startInvestigation({
        bill_upload_id: uploadResult?.bill_upload_id || null,
        demo_bill_id: selectedDemoId,
        complaint_text: complaintText,
        input_channel: inputChannel,
        override_fields: override,
      });

      router.push(`/investigations/${inv.id}`);
    } catch (err: any) {
      setError(err.message || "Investigation failed.");
      setRunning(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
          Investigate an Electricity Bill
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          Upload a PDF or photo of your electricity bill, describe your concern via text
          or voice, and let Bill Wakeel run a deterministic tariff audit.
        </p>
      </div>

      {error && (
        <div className="mt-6 flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleRunInvestigation} className="mt-8 space-y-8">
        {/* Step 1: Upload Bill */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold text-slate-900">
              1. Upload Bill Document (PDF or Image)
            </h2>
            <span className="text-xs text-slate-500">
              Private storage • Max 10 MB • PDF, PNG, JPG, WEBP
            </span>
          </div>

          <label className="mt-4 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50/70 px-6 py-8 text-center hover:border-brand-700 hover:bg-brand-50/40 transition">
            {uploading ? (
              <Loader2 className="h-8 w-8 animate-spin text-brand-900" />
            ) : (
              <FileUp className="h-8 w-8 text-brand-900" />
            )}
            <span className="mt-3 text-sm font-semibold text-slate-900">
              {uploading
                ? "Extracting bill details..."
                : selectedFile
                ? selectedFile.name
                : "Click to choose a bill PDF or image"}
            </span>
            <span className="mt-1 text-xs text-slate-500">
              Digital PDFs are parsed instantly with PyMuPDF. Scanned images use Gemini
              Vision (when configured) or editable confirmation.
            </span>
            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.webp"
              className="hidden"
              onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
            />
          </label>

          {uploadResult && (
            <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 text-xs text-emerald-950">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-semibold">
                  <CheckCircle2 className="h-4 w-4 text-emerald-700" />
                  Uploaded &amp; Parsed ({uploadResult.extraction_method})
                </span>
                <span className="font-mono">
                  Confidence: {Math.round(uploadResult.extraction_confidence * 100)}%
                </span>
              </div>
              {uploadResult.raw_text_preview && (
                <p className="mt-2 line-clamp-2 font-mono text-[11px] text-emerald-900/80">
                  {uploadResult.raw_text_preview}
                </p>
              )}
            </div>
          )}

          {/* Demo scenarios */}
          {demoBills.length > 0 && (
            <div className="mt-6 border-t border-slate-200 pt-5">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Or Try a Clearly Labelled DEMO Bill Scenario
                </p>
              </div>
              <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-3">
                {demoBills.map((d) => {
                  const active = selectedDemoId === d.id;
                  return (
                    <div
                      key={d.id}
                      className={`rounded-xl border p-3.5 transition ${
                        active
                          ? "border-brand-900 bg-brand-50/70 ring-1 ring-brand-900"
                          : "border-slate-200 bg-slate-50 hover:bg-white"
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => handleSelectDemo(d)}
                        className="w-full text-left"
                      >
                        <p className="text-xs font-bold text-slate-900">{d.title}</p>
                        <p className="mt-1 text-[11px] text-slate-600 leading-relaxed">
                          {d.description}
                        </p>
                      </button>
                      <div className="mt-2.5 flex items-center justify-between border-t border-slate-200/70 pt-2">
                        <a
                          href={api.demoBillPdfUrl(d.id)}
                          className="inline-flex items-center gap-1 text-[11px] font-medium text-brand-900 hover:underline"
                        >
                          <Download className="h-3 w-3" />
                          Download Sample PDF
                        </a>
                        <button
                          type="button"
                          onClick={() => handleSelectDemo(d)}
                          className="text-[11px] font-semibold text-brand-900 hover:underline"
                        >
                          {active ? "Selected ✓" : "Load Scenario"}
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </section>

        {/* Step 2: Confirm / Edit Extracted Fields */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-900">
                2. Extracted Bill Parameters
              </h2>
              <p className="text-xs text-slate-500">
                Review or adjust extracted numbers before deterministic verification.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setShowEditor(!showEditor)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              {showEditor ? "Hide Fields" : "Edit / Inspect Fields"}
            </button>
          </div>

          {showEditor && (
            <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <div>
                <label className="block text-xs font-medium text-slate-700">DISCO</label>
                <select
                  value={fields.disco}
                  onChange={(e) => setFields({ ...fields, disco: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="IESCO">IESCO (Primary MVP)</option>
                  <option value="LESCO">LESCO (Demo Fallback)</option>
                  <option value="MEPCO">MEPCO (Demo Fallback)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">
                  Consumer Category
                </label>
                <select
                  value={fields.consumer_category}
                  onChange={(e) =>
                    setFields({ ...fields, consumer_category: e.target.value })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="domestic_unprotected">Domestic Unprotected A-1(a)</option>
                  <option value="domestic_protected">Domestic Protected A-1(P)</option>
                  <option value="domestic_tou">Domestic Time-of-Use A-1(b)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">
                  Billing Month
                </label>
                <input
                  type="text"
                  value={fields.billing_month_label || ""}
                  onChange={(e) =>
                    setFields({ ...fields, billing_month_label: e.target.value })
                  }
                  placeholder="Sep 2026"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">
                  Period Start
                </label>
                <input
                  type="date"
                  value={fields.billing_period_start || ""}
                  onChange={(e) =>
                    setFields({ ...fields, billing_period_start: e.target.value })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-mono"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">
                  Period End
                </label>
                <input
                  type="date"
                  value={fields.billing_period_end || ""}
                  onChange={(e) =>
                    setFields({ ...fields, billing_period_end: e.target.value })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-mono"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">
                  Units Consumed (kWh) *
                </label>
                <input
                  type="number"
                  value={fields.units_consumed}
                  onChange={(e) =>
                    setFields({ ...fields, units_consumed: e.target.value })
                  }
                  placeholder="260"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-mono"
                />
              </div>

              {[
                ["billed_energy_charges_pkr", "Billed Energy Charges (PKR)"],
                ["billed_fixed_charges_pkr", "Billed Fixed Charges (PKR)"],
                ["billed_fpa_pkr", "Billed FPA (PKR)"],
                ["billed_qtr_pkr", "Billed QTA (PKR)"],
                ["billed_electricity_duty_pkr", "Billed Electricity Duty (PKR)"],
                ["billed_gst_pkr", "Billed GST (PKR)"],
                ["billed_tv_fee_pkr", "Billed TV Fee (PKR)"],
                ["billed_other_charges_pkr", "Other Charges (PKR)"],
                ["billed_total_pkr", "Total Payable on Bill (PKR) *"],
              ].map(([key, label]) => (
                <div key={key}>
                  <label className="block text-xs font-medium text-slate-700">
                    {label}
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    value={fields[key] ?? ""}
                    onChange={(e) => setFields({ ...fields, [key]: e.target.value })}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-mono"
                  />
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Step 3: Consumer Concern (Text or Voice) */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-base font-bold text-slate-900">
                3. Describe Your Concern (Text or Voice)
              </h2>
              <p className="text-xs text-slate-500">
                Explain in ordinary language why this bill seems wrong or confusing.
              </p>
            </div>
            <VoiceInputButton
              onTranscript={(spoken) => {
                setInputChannel("voice");
                setComplaintText((prev) => (prev ? `${prev} ${spoken}` : spoken));
              }}
            />
          </div>

          <textarea
            rows={4}
            value={complaintText}
            onChange={(e) => {
              setInputChannel("text");
              setComplaintText(e.target.value);
            }}
            placeholder="Example: My September IESCO bill jumped sharply even though my usage was around 260 units. Can you verify the slab charges and taxes?"
            className="mt-4 w-full rounded-xl border border-slate-300 px-4 py-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-900 focus:outline-none"
          />
        </section>

        <div className="flex items-center justify-end gap-4">
          <button
            type="submit"
            disabled={running}
            className="inline-flex items-center gap-2 rounded-xl bg-brand-900 px-6 py-3.5 text-sm font-semibold text-white shadow-sm hover:bg-brand-800 disabled:opacity-60 transition"
          >
            {running ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Running Deterministic Investigation...
              </>
            ) : (
              <>
                <Play className="h-4 w-4" />
                Run Bill Investigation
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
