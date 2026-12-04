"""Deterministic electricity consumption slab & Time-of-Use (ToU) calculator."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class SlabLineItem:
    slab_label: str
    units_in_slab: int
    rate_per_unit_pkr: float
    amount_pkr: float


@dataclass
class SlabCalculationResult:
    energy_charges_pkr: float
    slab_breakdown: List[SlabLineItem] = field(default_factory=list)
    slab_transition_notes: List[str] = field(default_factory=list)
    net_units_charged: int = 0


def calculate_energy_charges(
    units_consumed: int,
    slab_mode: str,
    slabs: List[Dict[str, Any]],
    peak_units: Optional[int] = None,
    offpeak_units: Optional[int] = None,
    peak_rate: Optional[float] = None,
    offpeak_rate: Optional[float] = None,
    exported_solar_units: int = 0,
    solar_export_rate: Optional[float] = None,
) -> SlabCalculationResult:
    """
    Deterministically compute energy charges using verified slab or ToU parameters.
    Supports:
      - progressive: incremental units billed per slab tier
      - flat_highest_slab: all units billed at the slab matching total units
      - tou: Peak and Off-Peak units billed separately
    """
    notes: List[str] = []
    breakdown: List[SlabLineItem] = []

    if units_consumed < 0:
        raise ValueError("units_consumed cannot be negative.")

    if slab_mode == "tou":
        if peak_units is None or offpeak_units is None:
            raise ValueError("Time-of-Use calculation requires both peak_units and offpeak_units.")
        if peak_rate is None or offpeak_rate is None:
            raise ValueError("Time-of-Use tariff rule is missing peak/off-peak rates.")
        peak_amt = round(peak_units * peak_rate, 2)
        off_amt = round(offpeak_units * offpeak_rate, 2)
        breakdown.append(SlabLineItem("Peak Hours (ToU)", peak_units, peak_rate, peak_amt))
        breakdown.append(SlabLineItem("Off-Peak Hours (ToU)", offpeak_units, offpeak_rate, off_amt))
        total_energy = round(peak_amt + off_amt, 2)
        if exported_solar_units > 0 and solar_export_rate is not None:
            credit = round(exported_solar_units * solar_export_rate, 2)
            breakdown.append(
                SlabLineItem("Solar Net-Metering Export Credit", -exported_solar_units, solar_export_rate, -credit)
            )
            total_energy = round(max(0.0, total_energy - credit), 2)
        return SlabCalculationResult(
            energy_charges_pkr=total_energy,
            slab_breakdown=breakdown,
            slab_transition_notes=notes,
            net_units_charged=peak_units + offpeak_units,
        )

    sorted_slabs = sorted(slabs, key=lambda s: int(s["min_units"]))
    if not sorted_slabs:
        raise ValueError("Tariff rule contains no slabs.")

    if units_consumed == 0:
        return SlabCalculationResult(
            energy_charges_pkr=0.0,
            slab_breakdown=[],
            slab_transition_notes=["Zero units consumed; no energy slab charges applied."],
            net_units_charged=0,
        )

    if slab_mode == "flat_highest_slab":
        matched_slab = sorted_slabs[-1]
        for s in sorted_slabs:
            max_u = s.get("max_units")
            if units_consumed >= int(s["min_units"]) and (max_u is None or units_consumed <= int(max_u)):
                matched_slab = s
                break
        rate = float(matched_slab["rate_per_unit_pkr"])
        amt = round(units_consumed * rate, 2)
        breakdown.append(
            SlabLineItem(
                slab_label=f"{matched_slab['slab_label']} (All units at reached slab)",
                units_in_slab=units_consumed,
                rate_per_unit_pkr=rate,
                amount_pkr=amt,
            )
        )
        if matched_slab["min_units"] > 1:
            notes.append(
                f"Consumption ({units_consumed} kWh) crossed into slab '{matched_slab['slab_label']}', "
                f"applying {rate:.2f} PKR/kWh across units under non-progressive slab rules."
            )
        total_energy = amt
    else:
        # Progressive slab calculation
        remaining = units_consumed
        total_energy = 0.0
        for s in sorted_slabs:
            if remaining <= 0:
                break
            min_u = int(s["min_units"])
            max_u = int(s["max_units"]) if s.get("max_units") is not None else None
            # Slab span: e.g. 1..100 => 100 units, 101..200 => 100 units
            prev_floor = max(0, min_u - 1)
            capacity = (max_u - prev_floor) if max_u is not None else remaining
            units_here = min(remaining, max(0, capacity))
            if units_here > 0:
                rate = float(s["rate_per_unit_pkr"])
                amt = round(units_here * rate, 2)
                breakdown.append(SlabLineItem(s["slab_label"], units_here, rate, amt))
                total_energy = round(total_energy + amt, 2)
                remaining -= units_here

        if len(breakdown) > 1:
            notes.append(
                f"Consumption ({units_consumed} kWh) spanned {len(breakdown)} progressive tariff slabs."
            )

    if exported_solar_units > 0:
        if solar_export_rate is not None:
            credit = round(exported_solar_units * solar_export_rate, 2)
            breakdown.append(
                SlabLineItem(
                    "Solar Net-Metering Export Credit",
                    -exported_solar_units,
                    solar_export_rate,
                    -credit,
                )
            )
            total_energy = round(max(0.0, total_energy - credit), 2)
        else:
            notes.append(
                f"Bill reports {exported_solar_units} exported solar units, but verified net-metering export rate is absent in the active rule."
            )

    return SlabCalculationResult(
        energy_charges_pkr=round(total_energy, 2),
        slab_breakdown=breakdown,
        slab_transition_notes=notes,
        net_units_charged=units_consumed,
    )
