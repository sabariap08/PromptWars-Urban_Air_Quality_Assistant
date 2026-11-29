"""Private assembly helpers for household plan records and commutes."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.json_types import JsonObject
from app.domain.commute import commute_modes, compare_commutes, trip_pm_mean
from app.domain.config_records import EmissionFactorsConfig, ExposureConfig
from app.domain.models import CommuteComparison, HourPoint
from app.domain.records import HouseholdRecord, PlanRecord, RoutineRecord
from app.domain.time_windows import abbreviation, format_local, local_iso, next_occurrence
from app.services._plan_types import PlanRecordInputs
from app.services.data_store import emission_factors, exposure_assumptions

COMMUTE_ACTIVITIES = {"school_commute", "work_commute"}


def _commute_comparison(
    routine: RoutineRecord,
    hours: list[HourPoint],
    now: datetime,
    zone: ZoneInfo,
    factors: EmissionFactorsConfig,
    assumptions: ExposureConfig,
) -> CommuteComparison:
    """Build one commute comparison for a routine and forecast window."""
    current_mode = str(routine["mode"])
    modes = commute_modes(current_mode, factors)
    start = next_occurrence(str(routine["usual_start"]), now, zone)
    trip_pm = trip_pm_mean(hours, routine, now, zone)
    distance = routine["distance_km"]
    return CommuteComparison(
        routine_id=str(routine["id"]),
        member_id=str(routine["member_id"]),
        distance_km=distance,
        current_mode=current_mode,
        modes=compare_commutes(distance, modes, trip_pm, assumptions, factors),
        pm25_mean=trip_pm,
        time_label=format_local(start, zone),
    )


def build_commutes(
    household: HouseholdRecord, hours: list[HourPoint], now: datetime, zone: ZoneInfo
) -> list[CommuteComparison]:
    """Compare commute modes for every commute routine in a household.

    Args:
        household: Household record containing routines.
        hours: Validated hourly forecast points.
        now: UTC reference instant for the next routine occurrence.
        zone: Local timezone used for time labels.

    Returns:
        One comparison per school or work commute routine.

    """
    factors = emission_factors()
    assumptions = exposure_assumptions()
    routines = household["routines"]
    return [
        _commute_comparison(routine, hours, now, zone, factors, assumptions)
        for routine in routines
        if routine.get("activity") in COMMUTE_ACTIVITIES
    ]


def _data_notes(inputs: PlanRecordInputs) -> JsonObject:
    """Build the plan data-notes section from forecast and timezone context."""
    outlook = inputs.aqi.outlook
    return {
        "provider": inputs.forecast["source"],
        "provenance": inputs.forecast["provenance"],
        "fetched_at": inputs.forecast["fetched_at"],
        "completeness": inputs.forecast["completeness"],
        "label": inputs.aqi.label,
        "aqi_window_label": inputs.aqi.window_label,
        "outlook": outlook.horizon_label if outlook else "Not available",
        "smog_context": outlook.lingering_note if outlook else None,
        "timezone": inputs.prepared.zone.key,
        "timezone_defaulted": inputs.prepared.defaulted,
        "timezone_abbreviation": abbreviation(inputs.reference, inputs.prepared.zone),
        "timezone_warning": inputs.prepared.warning,
    }


def _narration(inputs: PlanRecordInputs) -> JsonObject:
    """Build the narration section with mode and reason metadata."""
    return {
        **inputs.narration.model_dump(mode="json"),
        "mode": inputs.mode,
        "reason_code": inputs.reason,
    }


def _status(inputs: PlanRecordInputs) -> JsonObject:
    """Build the plan status section from forecast and narration state."""
    return {
        "stale": inputs.stale,
        "demo_data": inputs.forecast["demo"],
        "low_confidence": inputs.low_confidence,
        "ai_mode": inputs.mode,
        "provider_error": inputs.provider_error,
    }


def build_plan_record(inputs: PlanRecordInputs) -> PlanRecord:
    """Assemble the JSON-safe plan record stored by the plan service.

    Args:
        inputs: All resolved values needed for one plan record.

    Returns:
        Plan mapping with data notes, impact, narration, and status.

    """
    generated_at = local_iso(inputs.reference, inputs.prepared.zone)
    return {
        "id": f"plan-{inputs.household_id}-{generated_at}",
        "household_id": inputs.household_id,
        "generated_at": generated_at,
        "generated_at_label": format_local(inputs.reference, inputs.prepared.zone),
        "location": inputs.prepared.location,
        "data_notes": _data_notes(inputs),
        "aqi": inputs.aqi.model_dump(mode="json"),
        "recommendations": inputs.analysis.recommendations,
        "impact": inputs.ledger.model_dump(mode="json"),
        "narration": _narration(inputs),
        "status": _status(inputs),
    }
