"""Private impact ledger construction for household plans."""

from __future__ import annotations

from collections.abc import Sequence

from app.domain.commute import avoided_co2e
from app.domain.config_records import ExposureConfig
from app.domain.exposure import exposure_range
from app.domain.impact import build_ledger
from app.domain.models import CommuteComparison, ExposureResult, ImpactLedger, Range, ShiftDecision
from app.domain.planner import sensitivity_key
from app.domain.records import HouseholdRecord, MemberRecord, RoutineRecord
from app.services.data_store import exposure_assumptions


def average_result(lows: list[float], highs: list[float]) -> ExposureResult:
    """Average exposure bounds, using 100 when no routine contributes a value.

    Args:
        lows: Lower exposure bounds to average.
        highs: Upper exposure bounds to average.

    Returns:
        An exposure result with rounded low and high index bounds.

    """
    average_low = sum(lows) / len(lows) if lows else 100.0
    average_high = sum(highs) / len(highs) if highs else 100.0
    return ExposureResult(
        index=Range(low=round(average_low, 2), high=round(average_high, 2)),
        raw=Range(low=0, high=0),
        factors={},
        sensitivity=1.0,
    )


def _exposure_indices(
    decision: ShiftDecision,
    routines: dict[str, RoutineRecord],
    members: dict[str, MemberRecord],
    pm: float,
    assumptions: ExposureConfig,
) -> tuple[float, float, float, float]:
    """Compute usual and planned exposure bounds for one timing decision."""
    routine = routines[decision.routine_id]
    member = members.get(decision.member_id, DEFAULT_MEMBER)
    duration = routine["duration_min"] / 60
    sensitivity = sensitivity_key(member)
    activity = routine["activity"]
    mode = routine["mode"]
    usual = exposure_range(pm, duration, activity, mode, assumptions, sensitivity)
    planned_mode = "indoor_filtered" if decision.action == "indoor" else mode
    plan = exposure_range(pm, duration, activity, planned_mode, assumptions, sensitivity)
    return usual.index.low, usual.index.high, plan.index.low, plan.index.high


DEFAULT_MEMBER: MemberRecord = {"id": "", "age_band": "adult", "sensitive": False}


def _routines_by_id(items: Sequence[RoutineRecord]) -> dict[str, RoutineRecord]:
    """Index stored routines by their string identifier."""
    return {item["id"]: item for item in items}


def _members_by_id(items: Sequence[MemberRecord]) -> dict[str, MemberRecord]:
    """Index stored members by their string identifier."""
    return {item["id"]: item for item in items}


def exposure_totals(
    decisions: list[ShiftDecision],
    household: HouseholdRecord,
    pm: float,
    assumptions: ExposureConfig,
) -> tuple[list[float], list[float], list[float], list[float]]:
    """Accumulate usual and planned exposure bounds for all timing decisions.

    Args:
        decisions: Selected routine timing decisions.
        household: Household routines and members used for exposure factors.
        pm: Mean PM2.5 applied to every routine.
        assumptions: Cached exposure assumptions.

    Returns:
        Four aligned lists of baseline low/high and planned low/high values.

    """
    routines = _routines_by_id(household["routines"])
    members = _members_by_id(household["members"])
    bounds = [
        _exposure_indices(decision, routines, members, pm, assumptions) for decision in decisions
    ]
    return (
        [item[0] for item in bounds],
        [item[1] for item in bounds],
        [item[2] for item in bounds],
        [item[3] for item in bounds],
    )


def build_impact(
    decisions: list[ShiftDecision],
    household: HouseholdRecord,
    pm: float,
    commutes: list[CommuteComparison],
    low_confidence: bool,
) -> ImpactLedger:
    """Build the impact ledger from exposure changes and avoided CO2e.

    Args:
        decisions: Selected routine timing decisions.
        household: Household records used for exposure factors.
        pm: Mean PM2.5 across available forecast hours.
        commutes: Compared commute options contributing CO2e savings.
        low_confidence: Whether the forecast falls below the confidence threshold.

    Returns:
        A JSON-safe impact ledger describing exposure and emissions changes.

    """
    assumptions = exposure_assumptions()
    totals = exposure_totals(decisions, household, pm, assumptions)
    baseline = average_result(totals[0], totals[1])
    planned = average_result(totals[2], totals[3])
    savings = [avoided_co2e(item)[0] for item in commutes]
    avoided = Range(
        low=round(sum(item.low for item in savings), 2),
        high=round(sum(item.high for item in savings), 2),
    )
    return build_ledger(baseline, planned, avoided, low_confidence)
