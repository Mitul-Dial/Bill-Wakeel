"""Bill data normalization and completeness verification."""

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Optional


CATEGORY_ALIASES = {
    "a-1": "domestic_unprotected",
    "a1": "domestic_unprotected",
    "a-1(a)": "domestic_unprotected",
    "domestic": "domestic_unprotected",
    "domestic_unprotected": "domestic_unprotected",
    "non-protected": "domestic_unprotected",
    "unprotected": "domestic_unprotected",
    "a-1(p)": "domestic_protected",
    "protected": "domestic_protected",
    "domestic_protected": "domestic_protected",
    "a-1(b)": "domestic_tou",
    "tou": "domestic_tou",
    "time_of_use": "domestic_tou",
    "domestic_tou": "domestic_tou",
    "a-2": "commercial",
    "commercial": "commercial",
}


@dataclass
class NormalizedBill:
    """Canonical representation of an electricity bill ready for deterministic calculation."""

    disco: str
    consumer_category: str
    billing_period_start: Optional[date]
    billing_period_end: Optional[date]
    billing_month_label: str
    units_consumed: Optional[int]
    peak_units: Optional[int]
    offpeak_units: Optional[int]
    exported_solar_units: int
    previous_reading: Optional[int]
    current_reading: Optional[int]
    previous_6_month_avg_units: Optional[int]
    billed_energy_charges_pkr: Optional[float]
    billed_fixed_charges_pkr: Optional[float]
    billed_fpa_pkr: Optional[float]
    billed_qtr_pkr: Optional[float]
    billed_electricity_duty_pkr: Optional[float]
    billed_gst_pkr: Optional[float]
    billed_tv_fee_pkr: Optional[float]
    billed_other_charges_pkr: float
    billed_arrears_pkr: float
    billed_total_pkr: Optional[float]
    late_payment_surcharge_pkr: float
    meter_status_note: Optional[str]
    missing_fields: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "disco": self.disco,
            "consumer_category": self.consumer_category,
            "billing_period_start": self.billing_period_start.isoformat() if self.billing_period_start else None,
            "billing_period_end": self.billing_period_end.isoformat() if self.billing_period_end else None,
            "billing_month_label": self.billing_month_label,
            "units_consumed": self.units_consumed,
            "peak_units": self.peak_units,
            "offpeak_units": self.offpeak_units,
            "exported_solar_units": self.exported_solar_units,
            "previous_reading": self.previous_reading,
            "current_reading": self.current_reading,
            "previous_6_month_avg_units": self.previous_6_month_avg_units,
            "billed_energy_charges_pkr": self.billed_energy_charges_pkr,
            "billed_fixed_charges_pkr": self.billed_fixed_charges_pkr,
            "billed_fpa_pkr": self.billed_fpa_pkr,
            "billed_qtr_pkr": self.billed_qtr_pkr,
            "billed_electricity_duty_pkr": self.billed_electricity_duty_pkr,
            "billed_gst_pkr": self.billed_gst_pkr,
            "billed_tv_fee_pkr": self.billed_tv_fee_pkr,
            "billed_other_charges_pkr": self.billed_other_charges_pkr,
            "billed_arrears_pkr": self.billed_arrears_pkr,
            "billed_total_pkr": self.billed_total_pkr,
            "late_payment_surcharge_pkr": self.late_payment_surcharge_pkr,
            "meter_status_note": self.meter_status_note,
            "missing_fields": self.missing_fields,
            "warnings": self.warnings,
        }


def _parse_date(val: Any) -> Optional[date]:
    if val is None:
        return None
    if isinstance(val, date):
        return val
    if isinstance(val, str) and val.strip():
        return date.fromisoformat(val.strip()[:10])
    return None


def _to_int(val: Any) -> Optional[int]:
    if val is None or val == "":
        return None
    return int(round(float(val)))


def _to_float(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    return round(float(val), 2)


def normalize_bill_data(raw: Dict[str, Any]) -> NormalizedBill:
    """Normalize raw extracted/input bill fields and flag missing or inconsistent inputs."""
    disco = str(raw.get("disco") or "IESCO").strip().upper()
    raw_cat = str(raw.get("consumer_category") or "domestic_unprotected").strip().lower()
    category = CATEGORY_ALIASES.get(raw_cat, raw_cat)

    period_start = _parse_date(raw.get("billing_period_start"))
    period_end = _parse_date(raw.get("billing_period_end"))
    month_label = str(raw.get("billing_month_label") or "").strip()
    if not month_label and period_end:
        month_label = period_end.strftime("%b %Y")
    elif not month_label:
        month_label = "Unspecified Period"

    units = _to_int(raw.get("units_consumed"))
    peak_units = _to_int(raw.get("peak_units"))
    offpeak_units = _to_int(raw.get("offpeak_units"))
    prev_reading = _to_int(raw.get("previous_reading"))
    curr_reading = _to_int(raw.get("current_reading"))

    warnings: List[str] = []
    if units is None and peak_units is not None and offpeak_units is not None:
        units = peak_units + offpeak_units
    if units is None and prev_reading is not None and curr_reading is not None and curr_reading >= prev_reading:
        units = curr_reading - prev_reading
        warnings.append("Units consumed derived from Current Reading minus Previous Reading.")

    if (
        units is not None
        and prev_reading is not None
        and curr_reading is not None
        and (curr_reading - prev_reading) != units
    ):
        warnings.append(
            f"Reading difference ({curr_reading - prev_reading} kWh) does not match billed units ({units} kWh)."
        )

    missing_fields: List[str] = []
    if units is None:
        missing_fields.append("units_consumed")
    if category == "domestic_tou" and (peak_units is None or offpeak_units is None):
        missing_fields.append("peak_and_offpeak_units")
    if raw.get("billed_total_pkr") is None:
        missing_fields.append("billed_total_pkr")

    return NormalizedBill(
        disco=disco,
        consumer_category=category,
        billing_period_start=period_start,
        billing_period_end=period_end,
        billing_month_label=month_label,
        units_consumed=units,
        peak_units=peak_units,
        offpeak_units=offpeak_units,
        exported_solar_units=_to_int(raw.get("exported_solar_units")) or 0,
        previous_reading=prev_reading,
        current_reading=curr_reading,
        previous_6_month_avg_units=_to_int(raw.get("previous_6_month_avg_units")),
        billed_energy_charges_pkr=_to_float(raw.get("billed_energy_charges_pkr")),
        billed_fixed_charges_pkr=_to_float(raw.get("billed_fixed_charges_pkr")),
        billed_fpa_pkr=_to_float(raw.get("billed_fpa_pkr")),
        billed_qtr_pkr=_to_float(raw.get("billed_qtr_pkr")),
        billed_electricity_duty_pkr=_to_float(raw.get("billed_electricity_duty_pkr")),
        billed_gst_pkr=_to_float(raw.get("billed_gst_pkr")),
        billed_tv_fee_pkr=_to_float(raw.get("billed_tv_fee_pkr")),
        billed_other_charges_pkr=_to_float(raw.get("billed_other_charges_pkr")) or 0.0,
        billed_arrears_pkr=_to_float(raw.get("billed_arrears_pkr")) or 0.0,
        billed_total_pkr=_to_float(raw.get("billed_total_pkr")),
        late_payment_surcharge_pkr=_to_float(raw.get("late_payment_surcharge_pkr")) or 0.0,
        meter_status_note=raw.get("meter_status_note"),
        missing_fields=missing_fields,
        warnings=warnings,
    )
