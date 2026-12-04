"""Deterministic Fuel Price Adjustment (FPA) and Quarterly Tariff Adjustment (QTA) module."""

from dataclasses import dataclass


@dataclass
class AdjustmentsResult:
    fpa_pkr: float
    qtr_pkr: float
    fpa_rate_used: float
    qtr_rate_used: float
    notes: list[str]


def calculate_adjustments(
    units_consumed: int,
    fpa_rate_per_unit: float,
    qtr_rate_per_unit: float,
    seasonal_multiplier: float = 1.0,
) -> AdjustmentsResult:
    """Compute FPA and QTA charges deterministically."""
    notes: list[str] = []
    fpa = round(units_consumed * fpa_rate_per_unit, 2)
    qtr = round(units_consumed * qtr_rate_per_unit * seasonal_multiplier, 2)

    notes.append(f"FPA computed as {units_consumed} kWh × {fpa_rate_per_unit:.4f} PKR/kWh = {fpa:.2f} PKR.")
    notes.append(
        f"QTA computed as {units_consumed} kWh × {qtr_rate_per_unit:.4f} PKR/kWh = {qtr:.2f} PKR."
    )
    if seasonal_multiplier != 1.0:
        notes.append(f"Seasonal tariff factor {seasonal_multiplier:.2f} applied to QTA.")

    return AdjustmentsResult(
        fpa_pkr=fpa,
        qtr_pkr=qtr,
        fpa_rate_used=fpa_rate_per_unit,
        qtr_rate_used=qtr_rate_per_unit,
        notes=notes,
    )
