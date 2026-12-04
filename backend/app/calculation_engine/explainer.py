"""Plain-language explanation formatter for deterministic calculation breakdowns."""

from typing import Any, Dict, List


def build_calculation_explanation(
    comparison_result: Dict[str, Any],
    breakdown: Dict[str, Any] | None,
    rule_title: str | None,
) -> str:
    """Produce a clear, non-technical summary of how the deterministic calculation worked."""
    category = comparison_result["result_category"]
    diff = comparison_result.get("difference_pkr")
    billed = comparison_result.get("billed_total_pkr")
    expected = comparison_result.get("expected_total_pkr")

    if category == "insufficient_information":
        return (
            "Bill Wakeel could not complete a full deterministic verification because required bill fields "
            "or a verified tariff schedule for this billing period were missing. Review the listed limitations "
            "and verify or supply the missing details."
        )

    demo_tag = (
        " (calculated against clearly labelled DEMO tariff parameters for demonstration)"
        if breakdown and breakdown.get("is_demo_data")
        else ""
    )

    lines: List[str] = []
    if billed is not None and expected is not None and diff is not None:
        if abs(diff) <= 15.0:
            lines.append(
                f"Your billed total of PKR {billed:,.2f} aligns with the deterministic calculation of "
                f"PKR {expected:,.2f} under {rule_title or 'the applicable tariff rule'}{demo_tag} "
                f"(minor rounding difference: PKR {diff:+,.2f})."
            )
        elif diff > 0:
            lines.append(
                f"Your billed total of PKR {billed:,.2f} exceeds the deterministic expected amount of "
                f"PKR {expected:,.2f} by PKR {diff:,.2f} under {rule_title or 'the applicable tariff rule'}{demo_tag}."
            )
        else:
            lines.append(
                f"Your billed total of PKR {billed:,.2f} is PKR {abs(diff):,.2f} lower than the deterministic "
                f"estimate of PKR {expected:,.2f}{demo_tag}."
            )

    if category == "possible_meter_or_reading_issue":
        lines.append(
            "Although the arithmetic matches the billed units, the billed consumption appears anomalous "
            "relative to meter reading progression or historical average. A bill alone cannot prove meter "
            "fault or tampering; an on-site meter check or reading photo verification is recommended."
        )
    elif category == "unusual_charge_requiring_verification":
        lines.append(
            "An unusual surcharge, arrear, or unexplained line item appears on the bill that requires "
            "itemized clarification from your distribution company."
        )
    elif category == "potential_tariff_or_regulatory_issue":
        lines.append(
            "One or more tariff components (such as slab rate, FPA, or QTA) diverge from the verified "
            "regulatory schedule for this billing period."
        )

    return " ".join(lines)
