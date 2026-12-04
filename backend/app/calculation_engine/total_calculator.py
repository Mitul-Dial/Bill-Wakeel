"""Total payable orchestrator combining slabs, fixed charges, adjustments, and taxes."""

from typing import Any, Dict

from app.calculation_engine.adjustments import calculate_adjustments
from app.calculation_engine.fixed_charges import calculate_fixed_charges
from app.calculation_engine.normalizer import NormalizedBill
from app.calculation_engine.slab_calculator import calculate_energy_charges
from app.calculation_engine.taxes import calculate_taxes
from app.models.regulatory import TariffRule


def calculate_expected_bill(bill: NormalizedBill, rule: TariffRule) -> Dict[str, Any]:
    """
    Execute complete deterministic bill calculation from a NormalizedBill and verified TariffRule.
    Returns an immutable dictionary breakdown suitable for storage in CalculationTrace.
    """
    if bill.units_consumed is None:
        raise ValueError("Cannot calculate bill without units_consumed.")

    slabs_payload = [
        {
            "slab_label": s.slab_label,
            "min_units": s.min_units,
            "max_units": s.max_units,
            "rate_per_unit_pkr": s.rate_per_unit_pkr,
        }
        for s in rule.slabs
    ]

    extra = rule.additional_parameters or {}
    solar_rate = extra.get("net_metering_export_rate_pkr")
    seasonal_mult = float(extra.get("seasonal_multiplier", 1.0))

    slab_res = calculate_energy_charges(
        units_consumed=bill.units_consumed,
        slab_mode=rule.slab_mode,
        slabs=slabs_payload,
        peak_units=bill.peak_units,
        offpeak_units=bill.offpeak_units,
        peak_rate=rule.peak_rate_per_unit,
        offpeak_rate=rule.offpeak_rate_per_unit,
        exported_solar_units=bill.exported_solar_units,
        solar_export_rate=float(solar_rate) if solar_rate is not None else None,
    )

    fixed_pkr, fixed_note = calculate_fixed_charges(
        units_consumed=bill.units_consumed,
        fixed_charge_pkr=rule.fixed_charge_pkr,
        threshold_units=rule.fixed_charge_threshold_units,
    )

    adj_res = calculate_adjustments(
        units_consumed=bill.units_consumed,
        fpa_rate_per_unit=rule.fpa_rate_per_unit,
        qtr_rate_per_unit=rule.qtr_rate_per_unit,
        seasonal_multiplier=seasonal_mult,
    )

    tax_res = calculate_taxes(
        energy_charges_pkr=slab_res.energy_charges_pkr,
        fixed_charges_pkr=fixed_pkr,
        fpa_pkr=adj_res.fpa_pkr,
        qtr_pkr=adj_res.qtr_pkr,
        electricity_duty_pct=rule.electricity_duty_pct,
        gst_pct=rule.gst_pct,
        tv_fee_pkr=rule.tv_fee_pkr,
        consumer_category=rule.consumer_category,
    )

    current_bill_expected = round(
        slab_res.energy_charges_pkr
        + fixed_pkr
        + adj_res.fpa_pkr
        + adj_res.qtr_pkr
        + tax_res.total_taxes_pkr,
        2,
    )

    total_payable_expected = round(
        current_bill_expected + bill.billed_arrears_pkr + bill.billed_other_charges_pkr,
        2,
    )

    return {
        "tariff_rule_id": rule.id,
        "tariff_rule_code": rule.rule_code,
        "tariff_rule_version": rule.version,
        "is_demo_data": rule.is_demo_data,
        "slab_mode": rule.slab_mode,
        "units_charged": slab_res.net_units_charged,
        "slab_breakdown": [
            {
                "slab_label": item.slab_label,
                "units_in_slab": item.units_in_slab,
                "rate_per_unit_pkr": item.rate_per_unit_pkr,
                "amount_pkr": item.amount_pkr,
            }
            for item in slab_res.slab_breakdown
        ],
        "energy_charges_pkr": slab_res.energy_charges_pkr,
        "fixed_charges_pkr": fixed_pkr,
        "fpa_pkr": adj_res.fpa_pkr,
        "qtr_pkr": adj_res.qtr_pkr,
        "electricity_duty_pkr": tax_res.electricity_duty_pkr,
        "gst_pkr": tax_res.gst_pkr,
        "tv_fee_pkr": tax_res.tv_fee_pkr,
        "total_taxes_pkr": tax_res.total_taxes_pkr,
        "current_bill_expected_pkr": current_bill_expected,
        "arrears_included_pkr": bill.billed_arrears_pkr,
        "other_charges_included_pkr": bill.billed_other_charges_pkr,
        "expected_total_pkr": total_payable_expected,
        "notes": [
            *slab_res.slab_transition_notes,
            fixed_note,
            *adj_res.notes,
            *tax_res.notes,
        ],
    }
