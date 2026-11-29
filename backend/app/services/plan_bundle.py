"""Grounded LLM bundle and final plan record input construction."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from app.core.security import sanitize_text
from app.domain.commute import avoided_co2e
from app.domain.config_records import ExposureConfig
from app.domain.exposure import ExposureContext, exposure_range
from app.domain.impact import build_ledger
from app.domain.models import CommuteComparison, ExposureResult, ImpactLedger, Range, ShiftDecision
from app.domain.planner import sensitivity_key
from app.domain.records import (
    ForecastPayload,
    HouseholdRecord,
    MemberRecord,
    RecommendationRecord,
    RoutineRecord,
)
from app.services.data_store import exposure_assumptions
from app.services.llm.contracts import AnalysisBundle, DataNotes, ItemContract, NarrationOutput
from app.services.llm.prompts import PROMPT_VERSION
from app.services.plan_assembly import PlanRecordInputs
from app.services.plan_context import PlanBuild, is_stale

DEFAULT_MEMBER: MemberRecord = {"id": "", "age_band": "adult", "sensitive": False}

if TYPE_CHECKING:
    from app.services.plan import PlanService


def _item(record: RecommendationRecord) -> ItemContract:
    """Convert one JSON recommendation into a strict LLM item contract."""
    return ItemContract(
        item_id=record["item_id"],
        rule_id=record["evidence"]["rule_id"],
        member_id=record["member_id"],
        action=record["action"],
        facts=record["facts"],
        assumptions=record["assumptions"],
        confidence=record["confidence"],
    )


def _data_notes(forecast: ForecastPayload) -> DataNotes:
    """Extract strict forecast notes from an enriched forecast payload."""
    return DataNotes(
        provider=forecast["source"],
        provenance=forecast["provenance"],
        fetched_at=forecast["fetched_at"],
        completeness=forecast["completeness"],
        cpcb_style_aqi=forecast["aqi"]["value"],
        category=forecast["aqi"]["category"],
    )


def _summary(household: HouseholdRecord) -> str:
    """Describe household size, routines, and location for the LLM bundle."""
    return (
        f"{len(household['members'])} members, {len(household['routines'])} routines, "
        f"location {household['location']['display_name']} "
        f"({household['location'].get('timezone', 'Asia/Kolkata')})"
    )


def build_bundle(
    household: HouseholdRecord,
    forecast: ForecastPayload,
    recommendations: list[RecommendationRecord],
    user_note: str,
) -> AnalysisBundle:
    """Build a strict LLM bundle from household, forecast, and recommendations."""
    return AnalysisBundle(
        prompt_version=PROMPT_VERSION,
        locale="en",
        data_notes=_data_notes(forecast),
        household_summary=_summary(household),
        items=[_item(item) for item in recommendations],
        user_note=sanitize_text(user_note),
    )


def average_result(lows: list[float], highs: list[float]) -> ExposureResult:
    """Average exposure bounds, using 100 when no routine contributes a value."""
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
    context = ExposureContext(assumptions, sensitivity)
    usual = exposure_range(pm, duration, activity, mode, context)
    planned_mode = "indoor_filtered" if decision.action == "indoor" else mode
    plan = exposure_range(pm, duration, activity, planned_mode, context)
    return usual.index.low, usual.index.high, plan.index.low, plan.index.high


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
    """Accumulate usual and planned exposure bounds for all timing decisions."""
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
    """Build the impact ledger from exposure changes and avoided CO2e."""
    totals = exposure_totals(decisions, household, pm, exposure_assumptions())
    baseline = average_result(totals[0], totals[1])
    planned = average_result(totals[2], totals[3])
    savings = [avoided_co2e(item)[0] for item in commutes]
    avoided = Range(
        low=round(sum(item.low for item in savings), 2),
        high=round(sum(item.high for item in savings), 2),
    )
    return build_ledger(baseline, planned, avoided, low_confidence)


def build_record_inputs(
    service: PlanService,
    build: PlanBuild,
    narration: NarrationOutput,
    mode: str,
    reason: str | None,
) -> PlanRecordInputs:
    """Resolve narration, impact and freshness into plan record inputs."""
    analysis, context = build.analysis, build.context
    ledger = build_impact(
        analysis.decisions, build.household, context.pm, analysis.commutes, context.low_confidence
    )
    return PlanRecordInputs(
        build.household_id,
        build.household,
        build.prepared,
        build.context.reference,
        build.context.forecast,
        build.context.aqi,
        build.analysis,
        narration,
        mode,
        reason,
        ledger,
        build.context.low_confidence,
        is_stale(build.context.forecast, service.config.forecast_ttl_seconds),
        service.air.last_provider_error,
    )
