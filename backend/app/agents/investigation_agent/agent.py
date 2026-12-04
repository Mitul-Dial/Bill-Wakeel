"""Bill Investigation Agent: structured tool calling + deterministic calculation verification."""

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.calculation_engine.comparator import RESULT_CATEGORIES, compare_and_classify
from app.calculation_engine.explainer import build_calculation_explanation
from app.calculation_engine.normalizer import NormalizedBill, normalize_bill_data
from app.calculation_engine.rule_selector import select_applicable_tariff_rule
from app.calculation_engine.total_calculator import calculate_expected_bill
from app.core.config import get_settings
from app.models.regulatory import TariffRule
from app.regulatory.channels import get_official_complaint_channels


def _build_complaint_draft_text(
    bill: NormalizedBill,
    comparison: Dict[str, Any],
    breakdown: Optional[Dict[str, Any]],
    rule: Optional[TariffRule],
    complaint_text: Optional[str],
) -> Dict[str, str]:
    """Generate a factual, evidence-backed complaint letter for consumer review."""
    cat = comparison["result_category"]
    ref_display = "[Consumer Reference Number — verify before submission]"
    disco = bill.disco

    if cat == "consistent_with_verified_rules":
        subject = f"Billing Verification Summary — {disco} ({bill.billing_month_label})"
        body = (
            f"Note: Bill Wakeel's deterministic verification indicates your {bill.billing_month_label} "
            f"bill (PKR {bill.billed_total_pkr:,.2f}) is consistent with the applied tariff rules "
            f"({rule.rule_code if rule else 'N/A'}). No formal overbilling complaint is recommended unless "
            f"you suspect a physical meter fault. If you wish to request a meter accuracy test, submit Form "
            f"to your local {disco} SDO / XEN office."
        )
        return {
            "subject": subject,
            "recipient_office": f"{disco} Sub-Divisional Officer (SDO) / Customer Care",
            "body_text": body,
        }

    discrepancy_lines = []
    for d in comparison.get("discrepancy_items", []):
        discrepancy_lines.append(
            f"- {d['component']}: Billed PKR {d['billed_pkr']:,.2f} vs. Expected PKR {d['expected_pkr']:,.2f} "
            f"(Difference: PKR {d['difference_pkr']:+,.2f})"
        )
    discrepancy_block = "\n".join(discrepancy_lines) if discrepancy_lines else "- See attached deterministic calculation breakdown."

    diff = comparison.get("difference_pkr")
    diff_text = f"PKR {diff:,.2f}" if diff is not None else "undetermined amount"

    if cat == "possible_meter_or_reading_issue":
        subject = f"Request for Meter Reading Audit & Accuracy Check — {disco} ({bill.billing_month_label})"
        body = (
            f"To,\nThe Sub-Divisional Officer (SDO) / Revenue Officer,\n{disco}\n\n"
            f"Subject: {subject}\n\n"
            f"Reference No: {ref_display}\n"
            f"Billing Month: {bill.billing_month_label} | Units Billed: {bill.units_consumed or 'N/A'} kWh\n\n"
            "Respected Sir/Madam,\n\n"
            "I am writing to request an urgent reading verification and meter accuracy inspection for my electricity connection. "
            f"While the printed billing arithmetic matches {bill.units_consumed} kWh, the recorded consumption shows an unusual spike "
            f"compared to my historical average ({bill.previous_6_month_avg_units or 'N/A'} kWh).\n\n"
            f"Consumer Concern: {complaint_text or 'Sudden unexplained jump in billed units.'}\n\n"
            "I respectfully request:\n"
            "1. Photographic re-verification of the current and previous meter readings.\n"
            "2. Check meter / accuracy inspection under applicable NEPRA Consumer Service Manual procedures.\n"
            "3. Adjustment of the bill if a reading or meter error is confirmed.\n\n"
            "Note: This draft was prepared with Bill Wakeel for consumer review and does not claim meter fault without physical inspection.\n\n"
            "Sincerely,\n[Consumer Name & Signature]\n[Phone Number]"
        )
        return {
            "subject": subject,
            "recipient_office": f"{disco} Sub-Divisional Officer (SDO) / Meter Testing Lab",
            "body_text": body,
        }

    subject = f"Formal Billing Discrepancy Review Request — {disco} ({bill.billing_month_label})"
    rule_ref = f"{rule.rule_code} v{rule.version} ({rule.title})" if rule else "Applicable Tariff Schedule"
    expected_str = f"PKR {comparison['expected_total_pkr']:,.2f}" if comparison.get("expected_total_pkr") is not None else "N/A"
    billed_str = f"PKR {comparison['billed_total_pkr']:,.2f}" if comparison.get("billed_total_pkr") is not None else "N/A"

    body = (
        f"To,\nThe Revenue Officer / Sub-Divisional Officer (SDO),\n{disco}\n\n"
        f"Subject: {subject}\n\n"
        f"Consumer Reference No: {ref_display}\n"
        f"Billing Month: {bill.billing_month_label}\n"
        f"Category: {bill.consumer_category} | Units Consumed: {bill.units_consumed or 'N/A'} kWh\n\n"
        "Respected Sir/Madam,\n\n"
        "I am submitting this formal request for correction of my electricity bill for the above-mentioned billing period. "
        f"Based on a deterministic verification against {rule_ref}, my billed total of {billed_str} differs from the expected "
        f"calculation of {expected_str} (variance: {diff_text}).\n\n"
        "Summary of Identified Line-Item Variances:\n"
        f"{discrepancy_block}\n\n"
        f"Consumer Statement: {complaint_text or 'Requesting itemized recalculation and bill correction.'}\n\n"
        "I kindly request your office to:\n"
        "1. Review the slab application, adjustments (FPA/QTA), and tax computation for this bill.\n"
        "2. Issue a corrected bill or credit adjustment in the next billing cycle.\n"
        "3. Provide a written complaint tracking number for escalation to NEPRA Consumer Affairs if unresolved.\n\n"
        "Attached: Bill Wakeel Deterministic Calculation Evidence Report.\n\n"
        "Sincerely,\n[Consumer Name & Signature]\n[CNIC / Contact Number]"
    )
    return {
        "subject": subject,
        "recipient_office": f"{disco} Revenue Office / SDO (Escalate to NEPRA CMS if unresolved)",
        "body_text": body,
    }


def _generate_gemini_narrative(
    complaint_text: Optional[str],
    comparison: Dict[str, Any],
    breakdown: Optional[Dict[str, Any]],
    rule: Optional[TariffRule],
    agent_trace: List[Dict[str, Any]],
) -> tuple[str, str, str]:
    """
    Use Gemini API with structured tool context to produce plain-language consumer explanation.
    Strictly forbidden from performing math; uses deterministic outputs verbatim.
    Falls back cleanly when GEMINI_API_KEY is missing.
    """
    settings = get_settings()
    fallback_headline = comparison["result_label"]
    fallback_explanation = build_calculation_explanation(
        comparison, breakdown, rule.title if rule else None
    )

    if not settings.gemini_configured:
        agent_trace.append(
            {
                "step": "explanation_synthesis",
                "mode": "demo_fallback",
                "detail": "GEMINI_API_KEY not configured; generated deterministic consumer explanation.",
            }
        )
        return fallback_headline, fallback_explanation, "demo_fallback"

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)

        # Define structured tool declarations so Gemini operates as a genuine tool-calling agent
        def get_verified_calculation_summary() -> str:
            """Return the immutable deterministic calculation and comparison outputs."""
            return json.dumps(
                {
                    "verdict": comparison["result_category"],
                    "verdict_label": comparison["result_label"],
                    "confidence": comparison["confidence_level"],
                    "billed_total_pkr": comparison["billed_total_pkr"],
                    "expected_total_pkr": comparison["expected_total_pkr"],
                    "difference_pkr": comparison["difference_pkr"],
                    "discrepancy_items": comparison["discrepancy_items"],
                    "limitations": comparison["limitations"],
                    "rule_code": rule.rule_code if rule else None,
                    "is_demo_data": breakdown.get("is_demo_data") if breakdown else True,
                }
            )

        prompt = (
            "You are Bill Wakeel's Bill Investigation Agent helping an ordinary Pakistani electricity consumer.\n"
            f"Consumer complaint: {complaint_text or 'Please review my electricity bill.'}\n"
            "Call `get_verified_calculation_summary` first to inspect the exact deterministic Python math. "
            "NEVER invent or recalculate numbers. Explain the findings in simple, reassuring, transparent English "
            "(2 short paragraphs), clearly stating any limitations or whether DEMO tariff tables were used.\n"
            "Return final JSON: {\"headline\": \"...\", \"plain_explanation\": \"...\"}"
        )

        # Step 1: Tool-calling turn
        resp1 = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[get_verified_calculation_summary],
                temperature=0.2,
            ),
        )
        agent_trace.append(
            {
                "step": "gemini_tool_invocation",
                "mode": "gemini_tools",
                "detail": "Gemini Investigation Agent invoked verified deterministic calculation summary tool.",
            }
        )

        text_out = resp1.text or ""
        # Attempt JSON parse, or extract clean text
        cleaned = text_out.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`").replace("json\n", "", 1).strip()
        try:
            parsed = json.loads(cleaned)
            return (
                str(parsed.get("headline") or fallback_headline)[:290],
                str(parsed.get("plain_explanation") or fallback_explanation),
                "gemini_tools",
            )
        except Exception:
            if len(cleaned) > 30:
                return fallback_headline, cleaned, "gemini_tools"
    except Exception as exc:
        agent_trace.append(
            {
                "step": "gemini_fallback",
                "mode": "demo_fallback",
                "detail": f"Gemini API unavailable ({exc}); used deterministic explanation fallback.",
            }
        )

    return fallback_headline, fallback_explanation, "demo_fallback"


def run_bill_investigation(
    db: Session,
    raw_bill_fields: Dict[str, Any],
    complaint_text: Optional[str] = None,
) -> Dict[str, Any]:
    """
    End-to-end Bill Investigation Agent pipeline:
    1. Normalize bill inputs
    2. Retrieve verified applicable tariff rule for billing period
    3. Execute deterministic Python calculation engine
    4. Compare billed vs. expected & classify verdict
    5. Synthesize plain-language narrative (Gemini tool calling or deterministic fallback)
    6. Prepare reviewable complaint draft & official channel guidance
    """
    agent_trace: List[Dict[str, Any]] = []

    # Step 1: Normalize
    normalized = normalize_bill_data(raw_bill_fields)
    agent_trace.append(
        {
            "step": "normalize_bill_data",
            "tool": "calculation_engine.normalizer",
            "status": "ok",
            "summary": f"Normalized {normalized.disco} ({normalized.consumer_category}), units={normalized.units_consumed}, missing={normalized.missing_fields}",
        }
    )

    # Step 2: Retrieve historical/active verified rule
    rule, rule_notes = select_applicable_tariff_rule(
        db=db,
        disco=normalized.disco,
        consumer_category=normalized.consumer_category,
        billing_period_start=normalized.billing_period_start,
        billing_period_end=normalized.billing_period_end,
    )
    agent_trace.append(
        {
            "step": "lookup_verified_tariff_rules",
            "tool": "calculation_engine.rule_selector",
            "status": "found" if rule else "missing",
            "summary": f"Selected {rule.rule_code} v{rule.version}" if rule else "No verified rule found for period",
        }
    )

    # Step 3: Deterministic calculation
    breakdown: Optional[Dict[str, Any]] = None
    if rule is not None and "units_consumed" not in normalized.missing_fields:
        try:
            breakdown = calculate_expected_bill(normalized, rule)
            agent_trace.append(
                {
                    "step": "run_deterministic_calculation",
                    "tool": "calculation_engine.total_calculator",
                    "status": "ok",
                    "summary": f"Deterministic expected total = PKR {breakdown['expected_total_pkr']:,.2f}",
                }
            )
        except ValueError as exc:
            rule_notes.append(str(exc))
            agent_trace.append(
                {
                    "step": "run_deterministic_calculation",
                    "tool": "calculation_engine.total_calculator",
                    "status": "insufficient_inputs",
                    "summary": str(exc),
                }
            )

    # Step 4: Comparison & classification
    comparison = compare_and_classify(
        bill=normalized,
        breakdown=breakdown,
        rule_notes=rule_notes,
        complaint_text=complaint_text,
    )
    agent_trace.append(
        {
            "step": "classify_investigation",
            "tool": "calculation_engine.comparator",
            "status": comparison["result_category"],
            "summary": f"Verdict: {comparison['result_label']} (confidence: {comparison['confidence_level']})",
        }
    )

    # Step 5: Explanation synthesis
    headline, plain_explanation, agent_mode = _generate_gemini_narrative(
        complaint_text=complaint_text,
        comparison=comparison,
        breakdown=breakdown,
        rule=rule,
        agent_trace=agent_trace,
    )

    # Step 6: Supporting sources & complaint draft
    supporting_sources: List[Dict[str, Any]] = []
    if rule and rule.source_document:
        doc = rule.source_document
        supporting_sources.append(
            {
                "document_id": doc.id,
                "title": doc.title,
                "document_url": doc.document_url,
                "sha256_hash": doc.sha256_hash,
                "effective_from": rule.effective_from.isoformat(),
                "effective_to": rule.effective_to.isoformat() if rule.effective_to else "Present",
                "rule_code": rule.rule_code,
                "version": rule.version,
                "is_demo_data": rule.is_demo_data,
            }
        )

    complaint = _build_complaint_draft_text(
        bill=normalized,
        comparison=comparison,
        breakdown=breakdown,
        rule=rule,
        complaint_text=complaint_text,
    )
    channels = get_official_complaint_channels(normalized.disco)

    return {
        "normalized": normalized,
        "rule": rule,
        "breakdown": breakdown,
        "comparison": comparison,
        "headline": headline,
        "plain_explanation": plain_explanation,
        "agent_mode": agent_mode,
        "agent_trace": agent_trace,
        "supporting_sources": supporting_sources,
        "complaint": complaint,
        "official_channels": channels,
    }
