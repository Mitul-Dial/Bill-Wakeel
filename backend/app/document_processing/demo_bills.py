"""Clearly labelled DEMO electricity bill scenarios and PDF bill generator for testing."""

from io import BytesIO
from typing import Any, Dict, List

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


DEMO_BILL_SCENARIOS: Dict[str, Dict[str, Any]] = {
    "demo_slab_overcharge": {
        "id": "demo_slab_overcharge",
        "title": "[DEMO] IESCO Bill — Slab Overcharge Discrepancy (260 kWh)",
        "description": "Demonstrates a confirmed calculation discrepancy where energy charges were overbilled compared to the progressive slab schedule.",
        "default_complaint": "My September IESCO bill jumped sharply for 260 units. Please check if my slab charges and taxes were calculated correctly.",
        "fields": {
            "disco": "IESCO",
            "consumer_category": "domestic_unprotected",
            "reference_number": "14141120884500",
            "billing_month_label": "Sep 2026",
            "billing_period_start": "2026-09-01",
            "billing_period_end": "2026-09-30",
            "previous_reading": 12400,
            "current_reading": 12660,
            "units_consumed": 260,
            "previous_6_month_avg_units": 235,
            "billed_energy_charges_pkr": 7540.00,  # Wrongly billed flat 29*260 instead of progressive 5540
            "billed_fixed_charges_pkr": 200.00,
            "billed_fpa_pkr": 468.00,
            "billed_qtr_pkr": 312.00,
            "billed_electricity_duty_pkr": 116.10,
            "billed_gst_pkr": 1554.50,
            "billed_tv_fee_pkr": 35.00,
            "billed_other_charges_pkr": 0.00,
            "billed_arrears_pkr": 0.00,
            "billed_total_pkr": 10225.60,
        },
    },
    "demo_consistent_protected": {
        "id": "demo_consistent_protected",
        "title": "[DEMO] IESCO Protected Bill — Consistent with Rules (145 kWh)",
        "description": "Demonstrates a bill that appears accurate and consistent with verified DEMO protected-tier rules.",
        "default_complaint": "I used 145 units in October and want to verify whether my protected category bill is accurate.",
        "fields": {
            "disco": "IESCO",
            "consumer_category": "domestic_protected",
            "reference_number": "14141120991122",
            "billing_month_label": "Oct 2026",
            "billing_period_start": "2026-10-01",
            "billing_period_end": "2026-10-31",
            "previous_reading": 4120,
            "current_reading": 4265,
            "units_consumed": 145,
            "previous_6_month_avg_units": 140,
            "billed_energy_charges_pkr": 1657.50,  # 100*10.50 + 45*13.50 = 1657.50
            "billed_fixed_charges_pkr": 0.00,
            "billed_fpa_pkr": 159.50,
            "billed_qtr_pkr": 108.75,
            "billed_electricity_duty_pkr": 24.86,
            "billed_gst_pkr": 351.11,
            "billed_tv_fee_pkr": 35.00,
            "billed_other_charges_pkr": 0.00,
            "billed_arrears_pkr": 0.00,
            "billed_total_pkr": 2336.72,
        },
    },
    "demo_meter_spike": {
        "id": "demo_meter_spike",
        "title": "[DEMO] IESCO Bill — Sudden Consumption Spike Requiring Meter Check",
        "description": "Demonstrates honest uncertainty: bill math matches printed 520 units, but units are 2.6x the 6-month average.",
        "default_complaint": "My bill suddenly doubled even though nothing changed at home. Is the bill wrong or is my meter faulty?",
        "fields": {
            "disco": "IESCO",
            "consumer_category": "domestic_unprotected",
            "reference_number": "14141120773311",
            "billing_month_label": "Aug 2026",
            "billing_period_start": "2026-08-01",
            "billing_period_end": "2026-08-31",
            "previous_reading": 9100,
            "current_reading": 9620,
            "units_consumed": 520,
            "previous_6_month_avg_units": 200,
            "billed_energy_charges_pkr": 14620.00,  # 100*16 + 100*22 + 100*29 + 220*36 = 14620
            "billed_fixed_charges_pkr": 200.00,
            "billed_fpa_pkr": 936.00,
            "billed_qtr_pkr": 624.00,
            "billed_electricity_duty_pkr": 222.30,
            "billed_gst_pkr": 2988.41,
            "billed_tv_fee_pkr": 35.00,
            "billed_other_charges_pkr": 0.00,
            "billed_arrears_pkr": 0.00,
            "billed_total_pkr": 19625.71,
            "meter_status_note": "High jump vs 6-month history",
        },
    },
}


def list_demo_bills() -> List[Dict[str, Any]]:
    return [
        {
            "id": v["id"],
            "title": v["title"],
            "description": v["description"],
            "default_complaint": v["default_complaint"],
            "fields": v["fields"],
        }
        for v in DEMO_BILL_SCENARIOS.values()
    ]


def generate_demo_bill_pdf(scenario_id: str) -> bytes:
    """Render a realistic, clearly watermarked DEMO electricity bill PDF for upload testing."""
    scenario = DEMO_BILL_SCENARIOS.get(scenario_id)
    if not scenario:
        raise KeyError(f"Unknown demo scenario '{scenario_id}'")
    f = scenario["fields"]

    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 15)
    c.drawString(50, height - 55, f"{f['disco']} ELECTRICITY BILL — DEMO SAMPLE DOCUMENT")
    c.setFont("Helvetica", 9)
    c.drawString(50, height - 72, "CLEARLY LABELLED DEMO BILL FOR BILL WAKEEL DEVELOPMENT & TESTING ONLY")

    y = height - 110
    lines = [
        f"Reference No: {f['reference_number']}",
        f"Tariff Category: {f['consumer_category']}",
        f"Bill Month: {f['billing_month_label']}",
        f"Period Start: {f['billing_period_start']}",
        f"Period End: {f['billing_period_end']}",
        f"Previous Reading: {f['previous_reading']}",
        f"Current Reading: {f['current_reading']}",
        f"Units Consumed: {f['units_consumed']}",
        f"6-Month Avg Units: {f.get('previous_6_month_avg_units', 0)}",
        "------------------------------------------------------------",
        f"Energy Charges: PKR {f['billed_energy_charges_pkr']:.2f}",
        f"Fixed Charges: PKR {f['billed_fixed_charges_pkr']:.2f}",
        f"Fuel Price Adjustment (FPA): PKR {f['billed_fpa_pkr']:.2f}",
        f"QTR Tariff Adjustment: PKR {f['billed_qtr_pkr']:.2f}",
        f"Electricity Duty: PKR {f['billed_electricity_duty_pkr']:.2f}",
        f"GST: PKR {f['billed_gst_pkr']:.2f}",
        f"TV Fee: PKR {f['billed_tv_fee_pkr']:.2f}",
        f"Other Charges: PKR {f['billed_other_charges_pkr']:.2f}",
        f"Arrears: PKR {f['billed_arrears_pkr']:.2f}",
        "------------------------------------------------------------",
        f"Payable Within Due Date: PKR {f['billed_total_pkr']:.2f}",
    ]
    c.setFont("Helvetica", 11)
    for line in lines:
        c.drawString(50, y, line)
        y -= 20

    c.showPage()
    c.save()
    return buf.getvalue()
