"""Deterministic electricity taxes and statutory duties module."""

from dataclasses import dataclass
from typing import List


@dataclass
class TaxesResult:
    electricity_duty_pkr: float
    gst_pkr: float
    tv_fee_pkr: float
    total_taxes_pkr: float
    notes: List[str]


def calculate_taxes(
    energy_charges_pkr: float,
    fixed_charges_pkr: float,
    fpa_pkr: float,
    qtr_pkr: float,
    electricity_duty_pct: float,
    gst_pct: float,
    tv_fee_pkr: float,
    consumer_category: str,
) -> TaxesResult:
    """
    Compute Electricity Duty, GST, and PTV Television Fee deterministically.
    Electricity Duty applies on Energy + Fixed charges; GST applies on Energy + Fixed + FPA + QTA + ED.
    """
    notes: List[str] = []
    ed_base = round(energy_charges_pkr + fixed_charges_pkr, 2)
    electricity_duty = round(ed_base * (electricity_duty_pct / 100.0), 2)

    gst_base = round(energy_charges_pkr + fixed_charges_pkr + fpa_pkr + qtr_pkr + electricity_duty, 2)
    gst = round(gst_base * (gst_pct / 100.0), 2)

    applied_tv_fee = round(tv_fee_pkr, 2) if consumer_category.startswith("domestic") else round(tv_fee_pkr, 2)
    total_taxes = round(electricity_duty + gst + applied_tv_fee, 2)

    notes.append(
        f"Electricity Duty ({electricity_duty_pct:.2f}% on {ed_base:.2f} PKR) = {electricity_duty:.2f} PKR."
    )
    notes.append(f"GST ({gst_pct:.2f}% on {gst_base:.2f} PKR) = {gst:.2f} PKR.")
    notes.append(f"PTV / TV Fee = {applied_tv_fee:.2f} PKR.")

    return TaxesResult(
        electricity_duty_pkr=electricity_duty,
        gst_pkr=gst,
        tv_fee_pkr=applied_tv_fee,
        total_taxes_pkr=total_taxes,
        notes=notes,
    )
