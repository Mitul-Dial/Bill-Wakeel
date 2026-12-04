"""Deterministic fixed charge calculation module."""

from typing import Optional, Tuple


def calculate_fixed_charges(
    units_consumed: int,
    fixed_charge_pkr: float,
    threshold_units: Optional[int] = None,
) -> Tuple[float, str]:
    """
    Compute monthly fixed charges based on verified rule threshold.
    If threshold_units is None, fixed_charge_pkr applies unconditionally.
    """
    if fixed_charge_pkr <= 0:
        return 0.0, "No fixed charge specified in applicable tariff rule."

    if threshold_units is not None and units_consumed < threshold_units:
        return (
            0.0,
            f"Units consumed ({units_consumed} kWh) are below the {threshold_units} kWh fixed-charge threshold.",
        )

    return (
        round(fixed_charge_pkr, 2),
        f"Fixed charge of {fixed_charge_pkr:.2f} PKR applied under verified rule.",
    )
