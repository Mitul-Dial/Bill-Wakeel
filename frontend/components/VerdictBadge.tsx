import {
  AlertTriangle,
  CheckCircle2,
  FileWarning,
  Gauge,
  HelpCircle,
  ShieldAlert,
} from "lucide-react";
import type { ResultCategory } from "@/types";

const CONFIG: Record<
  ResultCategory,
  { label: string; classes: string; Icon: typeof CheckCircle2 }
> = {
  confirmed_calculation_discrepancy: {
    label: "Confirmed Calculation Discrepancy",
    classes: "bg-red-50 text-red-800 border-red-200",
    Icon: ShieldAlert,
  },
  potential_tariff_or_regulatory_issue: {
    label: "Potential Tariff or Regulatory Issue",
    classes: "bg-orange-50 text-orange-800 border-orange-200",
    Icon: AlertTriangle,
  },
  unusual_charge_requiring_verification: {
    label: "Unusual Charge Requiring Verification",
    classes: "bg-amber-50 text-amber-800 border-amber-200",
    Icon: FileWarning,
  },
  consistent_with_verified_rules: {
    label: "Consistent with Verified Rules",
    classes: "bg-emerald-50 text-emerald-800 border-emerald-200",
    Icon: CheckCircle2,
  },
  insufficient_information: {
    label: "Insufficient Information",
    classes: "bg-slate-100 text-slate-700 border-slate-300",
    Icon: HelpCircle,
  },
  possible_meter_or_reading_issue: {
    label: "Possible Meter or Reading Issue",
    classes: "bg-indigo-50 text-indigo-800 border-indigo-200",
    Icon: Gauge,
  },
};

export function VerdictBadge({ category }: { category: ResultCategory }) {
  const cfg = CONFIG[category] || CONFIG.insufficient_information;
  const Icon = cfg.Icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${cfg.classes}`}
    >
      <Icon className="h-3.5 w-3.5" />
      {cfg.label}
    </span>
  );
}
