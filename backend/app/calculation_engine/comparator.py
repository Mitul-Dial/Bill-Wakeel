"""Billed vs. Expected comparison, discrepancy detection, and 6-category verdict classification."""

from typing import Any, Dict, List, Optional

from app.calculation_engine.normalizer import NormalizedBill


RESULT_CATEGORIES = {
    "confirmed_calculation_discrepancy": "Confirmed Calculation Discrepancy",
    "potential_tariff_or_regulatory_issue": "Potential Tariff or Regulatory Issue",
    "unusual_charge_requiring_verification": "Unusual Charge Requiring Verification",
    "consistent_with_verified_rules": "Consistent with Verified Rules",
    "insufficient_information": "Insufficient Information",
    "possible_meter_or_reading_issue": "Possible Meter or Reading Issue",
}

TOLERANCE_PKR = 15.0


def _compare_line_item(
    name: str, billed: Optional[float], expected: Optional[float]
) -> Optional[Dict[str, Any]]:
    if billed is None and expected is None:
        return None
    diff = None
    status = "not_itemized_on_bill"
    if billed is not None and expected is not None:
        diff = round(billed - expected, 2)
        if abs(diff) <= 5.0:
            status = "matched"
        elif diff > 5.0:
            status = "overcharged"
        else:
            status = "undercharged"
    return {
        "component": name,
        "billed_pkr": billed,
        "expected_pkr": expected,
        "difference_pkr": diff,
        "status": status,
    }


def compare_and_classify(
    bill: NormalizedBill,
    breakdown: Optional[Dict[str, Any]],
    rule_notes: List[str],
    complaint_text: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Compare billed amounts against deterministic breakdown and classify into one of the
    6 official investigation result categories with confidence and explicit limitations.
    """
    limitations: List[str] = list(rule_notes) + list(bill.warnings)

    if breakdown is None or "units_consumed" in bill.missing_fields or bill.billed_total_pkr is None:
        missing_str = ", ".join(bill.missing_fields) if bill.missing_fields else "verified tariff rule"
        limitations.append(f"Missing required inputs or rules: {missing_str}.")
        return {
            "result_category": "insufficient_information",
            "result_label": RESULT_CATEGORIES["insufficient_information"],
            "confidence_level": "low",
            "billed_total_pkr": bill.billed_total_pkr,
            "expected_total_pkr": breakdown["expected_total_pkr"] if breakdown else None,
            "difference_pkr": None,
            "discrepancy_items": [],
            "line_comparison": [],
            "limitations": limitations,
        }

    expected_total = breakdown["expected_total_pkr"]
    billed_total = bill.billed_total_pkr
    total_diff = round(billed_total - expected_total, 2)

    line_comparison: List[Dict[str, Any]] = []
    checks = [
        ("Energy / Slab Charges", bill.billed_energy_charges_pkr, breakdown["energy_charges_pkr"]),
        ("Fixed Charges", bill.billed_fixed_charges_pkr, breakdown["fixed_charges_pkr"]),
        ("Fuel Price Adjustment (FPA)", bill.billed_fpa_pkr, breakdown["fpa_pkr"]),
        ("Quarterly Tariff Adjustment (QTA)", bill.billed_qtr_pkr, breakdown["qtr_pkr"]),
        ("Electricity Duty", bill.billed_electricity_duty_pkr, breakdown["electricity_duty_pkr"]),
        ("General Sales Tax (GST)", bill.billed_gst_pkr, breakdown["gst_pkr"]),
        ("PTV / TV Fee", bill.billed_tv_fee_pkr, breakdown["tv_fee_pkr"]),
    ]
    for label, b_val, e_val in checks:
        row = _compare_line_item(label, b_val, e_val)
        if row is not None:
            line_comparison.append(row)

    discrepancy_items = [
        row for row in line_comparison if row["status"] in {"overcharged", "undercharged"}
    ]

    # Check if bill total arithmetic matches sum of billed components
    billed_parts = [
        x
        for x in [
            bill.billed_energy_charges_pkr,
            bill.billed_fixed_charges_pkr,
            bill.billed_fpa_pkr,
            bill.billed_qtr_pkr,
            bill.billed_electricity_duty_pkr,
            bill.billed_gst_pkr,
            bill.billed_tv_fee_pkr,
            bill.billed_other_charges_pkr,
            bill.billed_arrears_pkr,
        ]
        if x is not None
    ]
    sum_parts = round(sum(billed_parts), 2) if billed_parts else None
    internal_arithmetic_mismatch = (
        len(billed_parts) >= 4
        and sum_parts is not None
        and abs(billed_total - sum_parts) > TOLERANCE_PKR
    )
    if internal_arithmetic_mismatch and sum_parts is not None:
        discrepancy_items.append(
            {
                "component": "Bill Total vs. Sum of Printed Line Items",
                "billed_pkr": billed_total,
                "expected_pkr": sum_parts,
                "difference_pkr": round(billed_total - sum_parts, 2),
                "status": "overcharged" if billed_total > sum_parts else "undercharged",
            }
        )

    # Check for meter/reading anomalies
    meter_anomaly = False
    if (
        bill.previous_reading is not None
        and bill.current_reading is not None
        and bill.units_consumed is not None
        and abs((bill.current_reading - bill.previous_reading) - bill.units_consumed) > 2
    ):
        meter_anomaly = True
    if (
        bill.previous_6_month_avg_units is not None
        and bill.previous_6_month_avg_units > 0
        and bill.units_consumed is not None
        and bill.units_consumed >= bill.previous_6_month_avg_units * 2.2
        and abs(total_diff) <= TOLERANCE_PKR
    ):
        meter_anomaly = True
        limitations.append(
            f"Consumed units ({bill.units_consumed} kWh) are more than 2.2x your 6-month average "
            f"({bill.previous_6_month_avg_units} kWh). Paper billing math matches the printed units, "
            "so physical meter/reading verification is required."
        )
    if bill.meter_status_note and any(
        k in bill.meter_status_note.lower() for k in ["defective", "estimated", "average", "locked"]
    ):
        meter_anomaly = True
        limitations.append(f"Meter status note on bill: '{bill.meter_status_note}'.")

    # Classify verdict cleanly
    if internal_arithmetic_mismatch:
        result_category = "confirmed_calculation_discrepancy"
        confidence = "high"
    elif abs(total_diff) > TOLERANCE_PKR:
        # Distinguish slab/FPA/QTA tariff issue vs unexplained other charges vs confirmed math mismatch
        tariff_or_adj_issue = any(
            d["component"]
            in {
                "Fuel Price Adjustment (FPA)",
                "Quarterly Tariff Adjustment (QTA)",
                "Fixed Charges",
            }
            and d["difference_pkr"] is not None
            and d["difference_pkr"] > 10.0
            for d in discrepancy_items
        )
        energy_mismatch = any(
            d["component"] == "Energy / Slab Charges" and abs(d["difference_pkr"] or 0) > 10.0
            for d in discrepancy_items
        )
        if bill.billed_other_charges_pkr > 100.0 and not energy_mismatch and not tariff_or_adj_issue:
            result_category = "unusual_charge_requiring_verification"
            confidence = "medium"
            limitations.append(
                f"Bill includes PKR {bill.billed_other_charges_pkr:,.2f} in uncategorized 'other charges'."
            )
        elif energy_mismatch:
            result_category = "confirmed_calculation_discrepancy"
            confidence = "high"
        elif tariff_or_adj_issue:
            result_category = "potential_tariff_or_regulatory_issue"
            confidence = "high"
        else:
            result_category = "confirmed_calculation_discrepancy"
            confidence = "medium"
    elif meter_anomaly:
        result_category = "possible_meter_or_reading_issue"
        confidence = "medium"
    elif bill.billed_other_charges_pkr > 250.0:
        result_category = "unusual_charge_requiring_verification"
        confidence = "medium"
    else:
        result_category = "consistent_with_verified_rules"
        confidence = "high"

    if breakdown.get("is_demo_data"):
        limitations.append(
            "Verification used clearly labelled DEMO tariff tables. Confirm against official NEPRA/DISCO SROs before filing."
        )

    if complaint_text and "solar" in complaint_text.lower() and bill.exported_solar_units == 0:
        limitations.append(
            "You mentioned solar/net-metering, but exported solar kWh units were not detected on the bill."
        )

    return {
        "result_category": result_category,
        "result_label": RESULT_CATEGORIES[result_category],
        "confidence_level": confidence,
        "billed_total_pkr": billed_total,
        "expected_total_pkr": expected_total,
        "difference_pkr": total_diff,
        "discrepancy_items": discrepancy_items,
        "line_comparison": line_comparison,
        "limitations": limitations,
    }
