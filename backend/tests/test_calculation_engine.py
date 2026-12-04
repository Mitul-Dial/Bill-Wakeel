"""Unit tests for the deterministic calculation engine, slab boundaries, and historical tariff selection."""

from datetime import date
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.calculation_engine.comparator import compare_and_classify
from app.calculation_engine.normalizer import normalize_bill_data
from app.calculation_engine.rule_selector import select_applicable_tariff_rule
from app.calculation_engine.slab_calculator import calculate_energy_charges
from app.calculation_engine.total_calculator import calculate_expected_bill
from app.models import Base, TariffRule, TariffSlab


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()


def _make_sample_rule(
    rule_code: str,
    effective_from: date,
    effective_to: date | None = None,
    version: int = 1,
    verification_status: str = "verified",
    lifecycle_status: str = "effective",
    category: str = "domestic_unprotected",
    slab_mode: str = "progressive",
    slabs_data: list[tuple[str, int, int | None, float]] | None = None,
) -> TariffRule:
    rule = TariffRule(
        rule_code=rule_code,
        version=version,
        title=f"DEMO Rule {rule_code}",
        disco="IESCO",
        utility_type="electricity",
        consumer_category=category,
        lifecycle_status=lifecycle_status,
        verification_status=verification_status,
        is_demo_data=True,
        effective_from=effective_from,
        effective_to=effective_to,
        fixed_charge_pkr=200.0,
        fixed_charge_threshold_units=201,
        fpa_rate_per_unit=1.5,
        qtr_rate_per_unit=1.0,
        electricity_duty_pct=1.5,
        gst_pct=18.0,
        tv_fee_pkr=35.0,
        slab_mode=slab_mode,
        peak_rate_per_unit=48.0 if slab_mode == "tou" else None,
        offpeak_rate_per_unit=34.0 if slab_mode == "tou" else None,
    )
    if slabs_data is None and slab_mode != "tou":
        slabs_data = [
            ("1-100 Units", 1, 100, 16.0),
            ("101-200 Units", 101, 200, 22.0),
            ("201-300 Units", 201, 300, 28.0),
            ("301+ Units", 301, None, 38.0),
        ]
    for label, mn, mx, rate in (slabs_data or []):
        rule.slabs.append(
            TariffSlab(
                slab_label=label,
                min_units=mn,
                max_units=mx,
                rate_per_unit_pkr=rate,
            )
        )
    return rule


def test_progressive_slab_boundaries():
    slabs = [
        {"slab_label": "1-100", "min_units": 1, "max_units": 100, "rate_per_unit_pkr": 10.0},
        {"slab_label": "101-200", "min_units": 101, "max_units": 200, "rate_per_unit_pkr": 20.0},
        {"slab_label": "201-300", "min_units": 201, "max_units": 300, "rate_per_unit_pkr": 30.0},
    ]
    # Exactly at boundary 100
    r100 = calculate_energy_charges(100, "progressive", slabs)
    assert r100.energy_charges_pkr == 1000.0
    assert len(r100.slab_breakdown) == 1

    # Boundary 200 -> 100*10 + 100*20 = 3000
    r200 = calculate_energy_charges(200, "progressive", slabs)
    assert r200.energy_charges_pkr == 3000.0
    assert len(r200.slab_breakdown) == 2

    # Boundary 201 -> 100*10 + 100*20 + 1*30 = 3030
    r201 = calculate_energy_charges(201, "progressive", slabs)
    assert r201.energy_charges_pkr == 3030.0
    assert len(r201.slab_breakdown) == 3


def test_flat_highest_slab_transition():
    slabs = [
        {"slab_label": "1-200", "min_units": 1, "max_units": 200, "rate_per_unit_pkr": 20.0},
        {"slab_label": "201-300", "min_units": 201, "max_units": 300, "rate_per_unit_pkr": 30.0},
    ]
    res = calculate_energy_charges(205, "flat_highest_slab", slabs)
    assert res.energy_charges_pkr == 205 * 30.0
    assert len(res.slab_transition_notes) == 1


def test_historical_tariff_selection_and_unverified_exclusion(db_session):
    old_rule = _make_sample_rule(
        "IESCO-DOM-2026-H1",
        effective_from=date(2026, 1, 1),
        effective_to=date(2026, 6, 30),
        lifecycle_status="superseded",
        verification_status="verified",
    )
    new_rule = _make_sample_rule(
        "IESCO-DOM-2026-H2",
        effective_from=date(2026, 7, 1),
        effective_to=None,
        lifecycle_status="effective",
        verification_status="verified",
    )
    unverified_rule = _make_sample_rule(
        "IESCO-DOM-2026-UNVERIFIED",
        effective_from=date(2026, 7, 1),
        effective_to=None,
        version=99,
        lifecycle_status="proposed",
        verification_status="pending_review",
    )
    db_session.add_all([old_rule, new_rule, unverified_rule])
    db_session.commit()

    # Bill from March 2026 must select H1 rule, not H2
    chosen_march, _ = select_applicable_tariff_rule(
        db_session, "IESCO", "domestic_unprotected", date(2026, 3, 1), date(2026, 3, 31)
    )
    assert chosen_march is not None
    assert chosen_march.rule_code == "IESCO-DOM-2026-H1"

    # Bill from September 2026 must select verified H2 rule, never pending_review v99
    chosen_sept, _ = select_applicable_tariff_rule(
        db_session, "IESCO", "domestic_unprotected", date(2026, 9, 1), date(2026, 9, 30)
    )
    assert chosen_sept is not None
    assert chosen_sept.rule_code == "IESCO-DOM-2026-H2"


def test_discrepancy_detection_and_insufficient_info(db_session):
    rule = _make_sample_rule(
        "IESCO-DOM-TEST",
        effective_from=date(2026, 7, 1),
        effective_to=None,
    )
    db_session.add(rule)
    db_session.commit()

    bill = normalize_bill_data(
        {
            "disco": "IESCO",
            "consumer_category": "domestic_unprotected",
            "billing_period_start": "2026-09-01",
            "billing_period_end": "2026-09-30",
            "units_consumed": 250,
            "billed_energy_charges_pkr": 7500.0,  # expected = 100*16 + 100*22 + 50*28 = 5200
            "billed_total_pkr": 9900.0,
        }
    )
    breakdown = calculate_expected_bill(bill, rule)
    assert breakdown["energy_charges_pkr"] == 5200.0
    assert breakdown["fixed_charges_pkr"] == 200.0  # 250 >= 201 threshold

    comp = compare_and_classify(bill, breakdown, [])
    assert comp["result_category"] == "confirmed_calculation_discrepancy"
    assert comp["difference_pkr"] > 0

    # Missing units -> insufficient_information
    missing_bill = normalize_bill_data({"disco": "IESCO", "billed_total_pkr": 4500.0})
    comp_missing = compare_and_classify(missing_bill, None, ["Missing rule"])
    assert comp_missing["result_category"] == "insufficient_information"


def test_tou_and_solar_net_metering():
    slabs = []
    res = calculate_energy_charges(
        units_consumed=400,
        slab_mode="tou",
        slabs=slabs,
        peak_units=100,
        offpeak_units=300,
        peak_rate=48.0,
        offpeak_rate=34.0,
        exported_solar_units=120,
        solar_export_rate=22.0,
    )
    # 100*48 + 300*34 - 120*22 = 4800 + 10200 - 2640 = 12360
    assert res.energy_charges_pkr == 12360.0
