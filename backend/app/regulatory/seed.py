"""Seed clearly labelled DEMO tariff rules, real IESCO/NEPRA sources, and review-queue examples."""

from datetime import date, datetime, timezone
from sqlalchemy.orm import Session

from app.core.security import compute_sha256
from app.models.regulatory import (
    ActivityLog,
    RegulatoryDocument,
    RegulatorySource,
    TariffRule,
    TariffSlab,
)


def seed_regulatory_knowledge_base(db: Session) -> None:
    """Populate initial sources, demo regulatory documents, and versioned DEMO tariff rules if empty."""
    if db.query(RegulatorySource).count() > 0:
        return

    # 1. Monitored Official Sources (Honest scope: IESCO & NEPRA implemented; others planned)
    src_iesco = RegulatorySource(
        name="IESCO Official Tariff & Customer Portal",
        authority="IESCO",
        disco_scope="IESCO",
        utility_type="electricity",
        source_url="https://iesco.com.pk",
        source_format="html_pdf",
        monitoring_enabled=True,
        status="active",
        notes="Primary MVP distribution company source for Islamabad / Rawalpindi region.",
        last_checked_at=datetime.now(timezone.utc),
        last_check_result="Initialized with DEMO baseline pack; live HTTP scan available on demand.",
    )
    src_nepra = RegulatorySource(
        name="NEPRA Tariff Determinations & Notifications",
        authority="NEPRA",
        disco_scope="XWDISCOs / IESCO",
        utility_type="electricity",
        source_url="https://nepra.org.pk",
        source_format="html_pdf",
        monitoring_enabled=True,
        status="active",
        notes="Federal regulator portal publishing SROs, FPA, and QTA notifications.",
        last_checked_at=datetime.now(timezone.utc),
        last_check_result="Initialized with DEMO baseline pack; live HTTP scan available on demand.",
    )
    src_ogra = RegulatorySource(
        name="OGRA / SNGPL Gas Tariff Portal (Planned Expansion)",
        authority="OGRA",
        disco_scope="SNGPL",
        utility_type="gas",
        source_url="https://ogra.org.pk",
        source_format="html_pdf",
        monitoring_enabled=False,
        status="planned",
        notes="Architecture-ready placeholder for future natural gas billing support.",
    )
    db.add_all([src_iesco, src_nepra, src_ogra])
    db.flush()

    # 2. Seeded Documents (Clearly labelled DEMO baseline reference packs)
    doc_h1_text = b"DEMO REFERENCE PACK - IESCO Illustrative Domestic Tariff Schedule (2026 H1)"
    doc_h2_text = b"DEMO REFERENCE PACK - IESCO Illustrative Domestic & ToU Tariff Schedule (2026 H2)"
    doc_fpa_pending = b"CANDIDATE EXTRACTION - Unverified FPA Notice requiring Admin Review"
    doc_conflict = b"CONFLICTING EXTRACTION - Duplicate QTA Rate Draft needing Resolution"

    doc_h1 = RegulatoryDocument(
        source_id=src_nepra.id,
        title="[DEMO] IESCO Illustrative Domestic Tariff Schedule (Jan–Jun 2026)",
        document_type="tariff_schedule_demo",
        document_url="https://nepra.org.pk/tariff/Tariff_Distribution_IESCO.php",
        sha256_hash=compute_sha256(doc_h1_text),
        publication_date=date(2026, 1, 1),
        effective_from=date(2026, 1, 1),
        effective_to=date(2026, 6, 30),
        processing_status="processed",
        is_demo_data=True,
        extracted_summary="Clearly labelled DEMO historical tariff schedule (Jan–Jun 2026) used to demonstrate historical effective-date rule selection.",
        raw_metadata={"note": "DEMO DATA - Illustrative values only, not an official NEPRA SRO"},
    )
    doc_h2 = RegulatoryDocument(
        source_id=src_iesco.id,
        title="[DEMO] IESCO Illustrative Domestic, Protected & ToU Schedule (Jul 2026 Onward)",
        document_type="tariff_schedule_demo",
        document_url="https://iesco.com.pk",
        sha256_hash=compute_sha256(doc_h2_text),
        publication_date=date(2026, 7, 1),
        effective_from=date(2026, 7, 1),
        effective_to=None,
        processing_status="processed",
        is_demo_data=True,
        extracted_summary="Clearly labelled DEMO active tariff schedule for IESCO domestic unprotected, protected, and Time-of-Use bills.",
        raw_metadata={"note": "DEMO DATA - Illustrative values only, not an official NEPRA SRO"},
    )
    doc_pending = RegulatoryDocument(
        source_id=src_nepra.id,
        title="[DEMO CANDIDATE] Monthly Fuel Charges Adjustment Draft Notice (Review Required)",
        document_type="fpa_notification_draft",
        document_url="https://nepra.org.pk",
        sha256_hash=compute_sha256(doc_fpa_pending),
        publication_date=date(2026, 11, 18),
        effective_from=date(2026, 11, 1),
        effective_to=None,
        processing_status="extracted",
        is_demo_data=True,
        extracted_summary="Candidate extraction held in pending_review state until a human reviewer verifies FPA rate.",
    )
    doc_conflicted = RegulatoryDocument(
        source_id=src_nepra.id,
        title="[DEMO CONFLICT] Overlapping QTA Amendment Notice (Conflicting Effective Dates)",
        document_type="qta_notification_draft",
        document_url="https://nepra.org.pk",
        sha256_hash=compute_sha256(doc_conflict),
        publication_date=date(2026, 10, 5),
        effective_from=date(2026, 10, 1),
        effective_to=None,
        processing_status="conflict_detected",
        is_demo_data=True,
        extracted_summary="Overlaps with active H2 rule effective window. Flagged for admin conflict resolution.",
    )
    db.add_all([doc_h1, doc_h2, doc_pending, doc_conflicted])
    db.flush()

    # 3. Versioned DEMO Tariff Rules
    rule_h1 = TariffRule(
        source_document_id=doc_h1.id,
        rule_code="DEMO-IESCO-A1-2026-H1",
        version=1,
        title="[DEMO] IESCO Domestic Unprotected A-1(a) — Historical H1 2026",
        disco="IESCO",
        consumer_category="domestic_unprotected",
        lifecycle_status="superseded",
        verification_status="verified",
        is_demo_data=True,
        effective_from=date(2026, 1, 1),
        effective_to=date(2026, 6, 30),
        fixed_charge_pkr=150.0,
        fixed_charge_threshold_units=201,
        fpa_rate_per_unit=1.25,
        qtr_rate_per_unit=0.90,
        electricity_duty_pct=1.5,
        gst_pct=18.0,
        tv_fee_pkr=35.0,
        slab_mode="progressive",
        reviewed_by="System Demo Seed",
        reviewed_at=datetime.now(timezone.utc),
    )
    for label, mn, mx, rate in [
        ("1–100 Units (Demo)", 1, 100, 14.50),
        ("101–200 Units (Demo)", 101, 200, 20.50),
        ("201–300 Units (Demo)", 201, 300, 27.00),
        ("301–700 Units (Demo)", 301, 700, 34.50),
        ("Above 700 Units (Demo)", 701, None, 41.00),
    ]:
        rule_h1.slabs.append(TariffSlab(slab_label=label, min_units=mn, max_units=mx, rate_per_unit_pkr=rate))

    rule_h2 = TariffRule(
        source_document_id=doc_h2.id,
        rule_code="DEMO-IESCO-A1-2026-H2",
        version=2,
        title="[DEMO] IESCO Domestic Unprotected A-1(a) — Active H2 2026",
        disco="IESCO",
        consumer_category="domestic_unprotected",
        lifecycle_status="effective",
        verification_status="verified",
        is_demo_data=True,
        effective_from=date(2026, 7, 1),
        effective_to=None,
        fixed_charge_pkr=200.0,
        fixed_charge_threshold_units=201,
        fpa_rate_per_unit=1.80,
        qtr_rate_per_unit=1.20,
        electricity_duty_pct=1.5,
        gst_pct=18.0,
        tv_fee_pkr=35.0,
        slab_mode="progressive",
        reviewed_by="System Demo Seed",
        reviewed_at=datetime.now(timezone.utc),
    )
    for label, mn, mx, rate in [
        ("1–100 Units (Demo)", 1, 100, 16.00),
        ("101–200 Units (Demo)", 101, 200, 22.00),
        ("201–300 Units (Demo)", 201, 300, 29.00),
        ("301–700 Units (Demo)", 301, 700, 36.00),
        ("Above 700 Units (Demo)", 701, None, 43.00),
    ]:
        rule_h2.slabs.append(TariffSlab(slab_label=label, min_units=mn, max_units=mx, rate_per_unit_pkr=rate))

    rule_protected = TariffRule(
        source_document_id=doc_h2.id,
        rule_code="DEMO-IESCO-A1P-2026-H2",
        version=1,
        title="[DEMO] IESCO Domestic Protected A-1(P) (<=200 Units)",
        disco="IESCO",
        consumer_category="domestic_protected",
        lifecycle_status="effective",
        verification_status="verified",
        is_demo_data=True,
        effective_from=date(2026, 7, 1),
        effective_to=None,
        fixed_charge_pkr=0.0,
        fixed_charge_threshold_units=None,
        fpa_rate_per_unit=1.10,
        qtr_rate_per_unit=0.75,
        electricity_duty_pct=1.5,
        gst_pct=18.0,
        tv_fee_pkr=35.0,
        slab_mode="progressive",
        reviewed_by="System Demo Seed",
        reviewed_at=datetime.now(timezone.utc),
    )
    for label, mn, mx, rate in [
        ("1–100 Units Protected (Demo)", 1, 100, 10.50),
        ("101–200 Units Protected (Demo)", 101, 200, 13.50),
        ("Above 200 Exceeded (Demo)", 201, None, 29.00),
    ]:
        rule_protected.slabs.append(
            TariffSlab(slab_label=label, min_units=mn, max_units=mx, rate_per_unit_pkr=rate)
        )

    rule_tou = TariffRule(
        source_document_id=doc_h2.id,
        rule_code="DEMO-IESCO-A1B-TOU-2026",
        version=1,
        title="[DEMO] IESCO Domestic Time-of-Use A-1(b) Peak/Off-Peak",
        disco="IESCO",
        consumer_category="domestic_tou",
        lifecycle_status="effective",
        verification_status="verified",
        is_demo_data=True,
        effective_from=date(2026, 7, 1),
        effective_to=None,
        fixed_charge_pkr=400.0,
        fixed_charge_threshold_units=None,
        fpa_rate_per_unit=1.80,
        qtr_rate_per_unit=1.20,
        electricity_duty_pct=1.5,
        gst_pct=18.0,
        tv_fee_pkr=35.0,
        peak_rate_per_unit=46.00,
        offpeak_rate_per_unit=34.00,
        slab_mode="tou",
        additional_parameters={"net_metering_export_rate_pkr": 21.50},
        reviewed_by="System Demo Seed",
        reviewed_at=datetime.now(timezone.utc),
    )

    # Pending review candidate rule (NOT active until approved!)
    rule_pending = TariffRule(
        source_document_id=doc_pending.id,
        rule_code="DEMO-IESCO-A1-2026-NOV-CANDIDATE",
        version=3,
        title="[DEMO CANDIDATE] IESCO Domestic A-1(a) — Proposed FPA Update",
        disco="IESCO",
        consumer_category="domestic_unprotected",
        lifecycle_status="proposed",
        verification_status="pending_review",
        is_demo_data=True,
        effective_from=date(2026, 11, 1),
        effective_to=None,
        fixed_charge_pkr=200.0,
        fixed_charge_threshold_units=201,
        fpa_rate_per_unit=2.45,
        qtr_rate_per_unit=1.20,
        electricity_duty_pct=1.5,
        gst_pct=18.0,
        tv_fee_pkr=35.0,
        slab_mode="progressive",
        conflict_notes="Awaiting human verification of extracted FPA rate (2.45 PKR/kWh) against source PDF.",
    )
    rule_pending.slabs.append(
        TariffSlab(slab_label="1–100 Units (Demo)", min_units=1, max_units=100, rate_per_unit_pkr=16.0)
    )

    # Conflicted rule awaiting resolution
    rule_conflict = TariffRule(
        source_document_id=doc_conflicted.id,
        rule_code="DEMO-IESCO-A1-2026-CONFLICT",
        version=4,
        title="[DEMO CONFLICT] IESCO Domestic A-1(a) — Overlapping QTA Draft",
        disco="IESCO",
        consumer_category="domestic_unprotected",
        lifecycle_status="proposed",
        verification_status="conflicted",
        is_demo_data=True,
        effective_from=date(2026, 10, 1),
        effective_to=None,
        fixed_charge_pkr=200.0,
        fixed_charge_threshold_units=201,
        fpa_rate_per_unit=1.80,
        qtr_rate_per_unit=2.10,
        electricity_duty_pct=1.5,
        gst_pct=18.0,
        tv_fee_pkr=35.0,
        slab_mode="progressive",
        conflict_notes="Effective date overlaps with verified rule DEMO-IESCO-A1-2026-H2 and QTA differs (2.10 vs 1.20). Blocked from calculations.",
    )

    db.add_all([rule_h1, rule_h2, rule_protected, rule_tou, rule_pending, rule_conflict])
    db.add(
        ActivityLog(
            actor="regulatory_intelligence_agent",
            action="seeded_demo_regulatory_kb",
            entity_type="tariff_rule",
            details={
                "note": "Initialized IESCO/NEPRA sources and clearly labelled DEMO tariff rules.",
                "verified_rules": 4,
                "pending_review": 1,
                "conflicted": 1,
            },
        )
    )
    db.commit()
