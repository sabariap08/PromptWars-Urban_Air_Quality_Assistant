"""Routine selection and plan assembly."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from zoneinfo import ZoneInfo

from app.domain.config_records import BreakpointsConfig, ExposureConfig
from app.domain.models import HourPoint, Range, ShiftDecision
from app.domain.numeric import round_significant
from app.domain.records import MemberRecord, RoutineRecord
from app.domain.time_windows import format_local

from ._selection_types import Candidate as _Candidate
from ._selection_types import DecisionInputs, PlanInputs, PlanScores
from .candidates import scored_candidates
from .scoring import (
    action_for,
    exposure_for,
    member_label,
    pm_category,
    sensitivity_key,
    split_future,
    uncertainty_for,
    zone_for,
)


def _select(scored: list[_Candidate], usual: str) -> tuple[_Candidate, _Candidate]:
    best = min(scored, key=lambda item: item[2])
    usual_item = next(item for item in scored if item[0] == usual)
    return best, usual_item


def _improvement(usual_mean: float, best_mean: float, uncertainty: float) -> float:
    usual_score = usual_mean * (1 + uncertainty)
    best_score = best_mean * (1 + uncertainty)
    return (usual_score - best_score) / usual_score if usual_score else 0.0


def _decision_exposures(
    routine: RoutineRecord,
    best: _Candidate,
    usual: _Candidate,
    assumptions: ExposureConfig,
    sensitivity: str,
) -> tuple[Range, Range]:
    return (
        exposure_for(routine, usual[2], assumptions, sensitivity),
        exposure_for(routine, best[2], assumptions, sensitivity),
    )


def _chosen_candidate(action: str, best: _Candidate, usual: _Candidate) -> _Candidate:
    return best if action == "shift" else usual


def _decision_identity(routine: RoutineRecord, member: MemberRecord) -> tuple[str, ...]:
    return str(routine["id"]), str(member["id"]), member_label(member), str(routine["activity"])


def _decision(inputs: DecisionInputs) -> ShiftDecision:
    routine_id, member_id, label, activity = _decision_identity(inputs.routine, inputs.member)
    usual_exp, best_exp = _decision_exposures(
        inputs.routine, inputs.best, inputs.usual, inputs.assumptions, inputs.sensitivity
    )
    chosen = _chosen_candidate(inputs.action, inputs.best, inputs.usual)
    return ShiftDecision(
        routine_id=routine_id,
        member_id=member_id,
        member_label=label,
        activity=activity,
        action=inputs.action,
        usual_start=inputs.usual[0],
        suggested_start=chosen[0],
        suggested_start_local=format_local(chosen[1], inputs.zone),
        usual_exposure=usual_exp,
        best_exposure=best_exp if inputs.action == "shift" else usual_exp,
        improvement=round_significant(inputs.improvement),
        reason=inputs.reason,
        uncertainty=round_significant(inputs.uncertainty),
        peak_category=inputs.category,
    )


def _plan_scores(plan: PlanInputs) -> PlanScores:
    current, future = split_future(plan.hours, plan.now, plan.zone)
    scored = scored_candidates(plan.routine, future, current, plan.zone)
    usual = str(plan.routine.get("usual_start", plan.routine["window_start"]))
    best, usual_item = _select(scored, usual)
    sensitivity = sensitivity_key(plan.member)
    lead_hours = max(0.0, (best[1] - current).total_seconds() / 3600)
    uncertainty = uncertainty_for(
        future, plan.assumptions, plan.completeness, sensitivity, lead_hours
    )
    improvement = _improvement(usual_item[2], best[2], uncertainty)
    category = pm_category(best[2], plan.breakpoints)
    action, reason = action_for(
        improvement, uncertainty, category, plan.member, plan.min_improvement
    )
    return PlanScores(
        best, usual_item, action, reason, improvement, category, uncertainty, sensitivity
    )


def _decision_inputs(plan: PlanInputs, scores: PlanScores) -> DecisionInputs:
    return DecisionInputs(
        plan.routine,
        plan.member,
        plan.zone,
        scores.best,
        scores.usual,
        scores.action,
        scores.reason,
        scores.improvement,
        scores.category,
        scores.uncertainty,
        scores.sensitivity,
        plan.assumptions,
    )


def plan_routine(
    routine: RoutineRecord,
    member: MemberRecord,
    hours: Sequence[HourPoint],
    breakpoints: BreakpointsConfig,
    assumptions: ExposureConfig,
    completeness: float,
    min_improvement: float,
    now: datetime | None = None,
    timezone: str | ZoneInfo | None = None,
) -> ShiftDecision:
    """Evaluate future 30-minute candidates using whole-duration means and lead penalties."""
    zone = zone_for(timezone)
    plan = PlanInputs(
        routine,
        member,
        hours,
        zone,
        breakpoints,
        assumptions,
        completeness,
        min_improvement,
        now,
    )
    return _decision(_decision_inputs(plan, _plan_scores(plan)))


def _default_member(member_id: str) -> MemberRecord:
    """Return the default adult member used when a routine's member is missing."""
    return {"id": member_id, "age_band": "adult", "sensitive": False}


def plan_routines(
    routines: Sequence[RoutineRecord],
    members: Sequence[MemberRecord],
    hours: Sequence[HourPoint],
    breakpoints: BreakpointsConfig,
    assumptions: ExposureConfig,
    completeness: float,
    min_improvement: float,
    now: datetime | None = None,
    timezone: str | ZoneInfo | None = None,
) -> list[ShiftDecision]:
    """Plan flexible routines, using a default adult member when one is missing."""
    member_map = {str(member["id"]): member for member in members}
    return [
        plan_routine(
            routine,
            member_map.get(str(routine["member_id"]), _default_member(routine["member_id"])),
            hours,
            breakpoints,
            assumptions,
            completeness,
            min_improvement,
            now,
            timezone,
        )
        for routine in routines
        if routine.get("flexible", True)
    ]
