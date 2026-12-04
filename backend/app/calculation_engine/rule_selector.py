"""Deterministic tariff rule retrieval matched to DISCO, category, and billing period."""

from datetime import date
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session, joinedload

from app.models.regulatory import TariffRule


def select_applicable_tariff_rule(
    db: Session,
    disco: str,
    consumer_category: str,
    billing_period_start: Optional[date],
    billing_period_end: Optional[date],
) -> Tuple[Optional[TariffRule], List[str]]:
    """
    Retrieve the verified TariffRule applicable to the bill's billing period.
    Never uses unverified, rejected, or conflicted rules.
    Prefers exact date overlap with billing_period_end (or start) and highest version.
    """
    notes: List[str] = []
    target_date = billing_period_end or billing_period_start

    candidates = (
        db.query(TariffRule)
        .options(joinedload(TariffRule.slabs), joinedload(TariffRule.source_document))
        .filter(
            TariffRule.disco == disco.upper(),
            TariffRule.consumer_category == consumer_category,
            TariffRule.verification_status == "verified",
            TariffRule.lifecycle_status.in_(["effective", "superseded", "notified"]),
        )
        .order_by(TariffRule.effective_from.desc(), TariffRule.version.desc())
        .all()
    )

    if not candidates:
        notes.append(
            f"No verified tariff rules found in knowledge base for DISCO={disco}, category={consumer_category}."
        )
        return None, notes

    if target_date is None:
        # Without a billing period date, only return an active rule with a clear caveat
        active = [c for c in candidates if c.lifecycle_status == "effective" and c.effective_to is None]
        chosen = active[0] if active else candidates[0]
        notes.append(
            "Billing period dates were not available; selected latest verified effective rule as fallback."
        )
        return chosen, notes

    matching: List[TariffRule] = []
    for rule in candidates:
        starts_ok = rule.effective_from <= target_date
        ends_ok = rule.effective_to is None or target_date <= rule.effective_to
        if starts_ok and ends_ok:
            matching.append(rule)

    if not matching:
        notes.append(
            f"No verified tariff rule covers billing date {target_date.isoformat()} for {disco} / {consumer_category}."
        )
        return None, notes

    # Prefer active 'effective' over superseded if both match, then highest version
    matching.sort(
        key=lambda r: (
            1 if r.lifecycle_status == "effective" else 0,
            r.effective_from,
            r.version,
        ),
        reverse=True,
    )
    chosen = matching[0]
    if chosen.is_demo_data:
        notes.append(
            f"Calculation uses DEMO / ILLUSTRATIVE tariff rule '{chosen.rule_code}' (v{chosen.version}) for development demonstration."
        )
    return chosen, notes
