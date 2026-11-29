"""Assembly of commute comparisons, impact ledgers and final plan records."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.json_types import JsonObject
from app.domain.commute import CommuteContext, commute_modes, compare_commutes, trip_pm_mean
from app.domain.config_records import EmissionFactorsConfig, ExposureConfig
from app.domain.models import AqiResult, CommuteComparison, HourPoint, ImpactLedger
from app.domain.records import ForecastPayload, HouseholdRecord, PlanRecord, RoutineRecord
from app.domain.time_windows import abbreviation, format_local, local_iso, next_occurrence
from app.services.data_store import emission_factors, exposure_assumptions
from app.services.llm.contracts import NarrationOutput
from app.services.plan_context import PlanAnalysis, PreparedHousehold

COMMUTE_ACTIVITIES = {"school_commute", "work_commute"}


@dataclass(frozen=True)
class CommuteInputs:
    """Cached factors and local timing context for commute comparisons."""

    hours: list[HourPoint]
    now: datetime
    zone: ZoneInfo
    factors: EmissionFactorsConfig
    assumptions: ExposureConfig


@dataclass(frozen=True)
class PlanRecordInputs:
    """Resolved values used to assemble one plan record."""

    household_id: str
    household: HouseholdRecord
    prepared: PreparedHousehold
    reference: datetime
    forecast: ForecastPayload
    aqi: AqiResult
    analysis: PlanAnalysis
    narration: NarrationOutput
    mode: str
    reason: str | None
    ledger: ImpactLedger
    low_confidence: bool
    stale: bool
    provider_error: str | None


def _commute_comparison(routine: RoutineRecord, inputs: CommuteInputs) -> CommuteComparison:
    """Build one commute comparison for a routine and cached context."""
    current_mode = str(routine["mode"])
    modes = commute_modes(current_mode, inputs.factors)
    start = next_occurrence(str(routine["usual_start"]), inputs.now, inputs.zone)
    trip_pm = trip_pm_mean(inputs.hours, routine, inputs.now, inputs.zone)
    distance = routine["distance_km"]
    return CommuteComparison(
        routine_id=str(routine["id"]),
        member_id=str(routine["member_id"]),
        distance_km=distance,
        current_mode=current_mode,
        modes=compare_commutes(
            distance, modes, trip_pm, CommuteContext(inputs.assumptions, inputs.factors)
        ),
        pm25_mean=trip_pm,
        time_label=format_local(start, inputs.zone),
    )


def build_commutes(
    household: HouseholdRecord, hours: list[HourPoint], now: datetime, zone: ZoneInfo
) -> list[CommuteComparison]:
    """Compare commute modes for every commute routine in a household."""
    inputs = CommuteInputs(hours, now, zone, emission_factors(), exposure_assumptions())
    routines = household["routines"]
    return [
        _commute_comparison(routine, inputs)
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
    """Assemble the JSON-safe plan record stored by the plan service."""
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
