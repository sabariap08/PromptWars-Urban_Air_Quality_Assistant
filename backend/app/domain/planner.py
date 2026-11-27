"""Routine shifting with guard rails. All rankings and safety decisions are deterministic."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from app.domain.aqi import category_for, interpolate
from app.domain.exposure import exposure_range
from app.domain.models import HourPoint, ShiftDecision
from app.domain.numeric import prefix_sums, round_significant, weighted_window_mean
from app.domain.time_windows import (
    as_utc,
    format_local,
    hour_offset,
    next_occurrence,
    resolve_timezone,
    split_windows,
)

STEP_MINUTES = 30
SENSITIVE_CODES = {"poor", "very_poor", "severe"}
CAP_CODES = {"very_poor", "severe"}


def clock_to_hours(value: str) -> float:
    hour, minute = value.split(":", maxsplit=1)
    return int(hour) + int(minute) / 60


def candidate_starts(window_start: str, window_end: str, duration_min: float) -> list[str]:
    start, end = clock_to_hours(window_start), clock_to_hours(window_end)
    if end < start:
        end += 24
    result: list[str] = []
    cursor = start
    while cursor + duration_min / 60 <= end + 1e-9:
        total = int(cursor) % 24
        minutes = int(round((cursor - int(cursor)) * 60))
        result.append(f"{total:02d}:{minutes:02d}")
        cursor += STEP_MINUTES / 60
    return result


def pm_series(hours: Sequence[HourPoint]) -> list[float]:
    values = [point.values.get("pm2_5") for point in hours]
    fill = sum(value for value in values if value is not None) / max(
        1, sum(v is not None for v in values)
    )
    return [value if value is not None else fill for value in values]


def pm_category(mean_pm: float, breakpoints: dict[str, Any]) -> str:
    bands = breakpoints["pollutants"]["pm2_5"]["bands"]
    return category_for(interpolate(mean_pm, bands), breakpoints["categories"])[1]


def _zone_for(timezone: str | ZoneInfo | None) -> ZoneInfo:
    if timezone is None:
        return ZoneInfo("UTC")
    if isinstance(timezone, ZoneInfo):
        return timezone
    return resolve_timezone(timezone)[0]


def _reference_now(hours: Sequence[HourPoint], now: datetime | None) -> datetime:
    if now is not None:
        return as_utc(now)
    if hours:
        return as_utc(hours[0].timestamp)
    return datetime(1970, 1, 1, tzinfo=UTC)


def plan_routine(
    routine: dict[str, Any],
    member: dict[str, Any],
    hours: Sequence[HourPoint],
    breakpoints: dict[str, Any],
    assumptions: dict[str, Any],
    completeness: float,
    min_improvement: float,
    now: datetime | None = None,
    timezone: str | ZoneInfo | None = None,
) -> ShiftDecision:
    """Evaluate future 30-minute candidates using whole-duration means and lead penalties."""
    zone = _zone_for(timezone)
    current = _reference_now(hours, now)
    _, future = split_windows(hours, current, zone)
    values = pm_series(future)
    sums = prefix_sums(values)
    duration_h = float(routine["duration_min"]) / 60
    usual = str(routine.get("usual_start", routine["window_start"]))
    starts = candidate_starts(
        routine["window_start"], routine["window_end"], routine["duration_min"]
    )
    if usual not in starts:
        starts.append(usual)
    scored: list[tuple[str, datetime, float]] = []
    for start in starts:
        occurrence = next_occurrence(start, current, zone)
        offset = hour_offset(future, occurrence, zone)
        scored.append((start, occurrence, weighted_window_mean(values, offset, duration_h, sums)))
    best_start, best_occurrence, best_mean = min(scored, key=lambda item: item[2])
    usual_start, usual_occurrence, usual_mean = next(item for item in scored if item[0] == usual)
    sensitivity = sensitivity_key(member)
    lead_hours = max(0.0, (best_occurrence - current).total_seconds() / 3600)
    uncertainty = uncertainty_for(future, assumptions, completeness, sensitivity, lead_hours)
    usual_score = usual_mean * (1 + uncertainty)
    best_score = best_mean * (1 + uncertainty)
    improvement = (usual_score - best_score) / usual_score if usual_score else 0.0
    category = pm_category(best_mean, breakpoints)
    sensitive = member.get("sensitive", False) or member.get("age_band") in {"child", "elderly"}
    if category in CAP_CODES or (category in SENSITIVE_CODES and sensitive):
        action, reason = (
            "indoor",
            f"Best outdoor window is {category}; choose an indoor or shorter alternative.",
        )
    elif improvement >= min_improvement and improvement > uncertainty:
        action, reason = (
            "shift",
            f"About {improvement:.0%} lower modeled exposure across the whole activity.",
        )
    else:
        action, reason = (
            "keep",
            "Modeled improvement is smaller than the uncertainty band; keep the usual time.",
        )
    usual_exp = exposure_range(
        usual_mean,
        duration_h,
        routine["activity"],
        routine.get("mode", "outdoor"),
        assumptions,
        sensitivity,
    )
    best_exp = exposure_range(
        best_mean,
        duration_h,
        routine["activity"],
        routine.get("mode", "outdoor"),
        assumptions,
        sensitivity,
    )
    chosen_occurrence = best_occurrence if action == "shift" else usual_occurrence
    return ShiftDecision(
        routine_id=str(routine["id"]),
        member_id=str(member["id"]),
        member_label=member_label(member),
        activity=str(routine["activity"]),
        action=action,
        usual_start=usual,
        suggested_start=best_start if action == "shift" else usual,
        suggested_start_local=format_local(chosen_occurrence, zone),
        usual_exposure=usual_exp.index,
        best_exposure=best_exp.index if action == "shift" else usual_exp.index,
        improvement=round_significant(improvement),
        reason=reason,
        uncertainty=round_significant(uncertainty),
        peak_category=category,
    )


def sensitivity_key(member: dict[str, Any]) -> str:
    if member.get("sensitive"):
        return "sensitive"
    return str(member.get("age_band", "adult"))


def member_label(member: dict[str, Any]) -> str:
    return f"member {member['id']} ({member.get('age_band', 'adult')})"


def uncertainty_for(
    hours: Sequence[HourPoint],
    assumptions: dict[str, Any],
    completeness: float,
    sensitivity: str,
    lead_hours: float = 0.0,
) -> float:
    config = assumptions["uncertainty"]
    lead_penalty = float(config["lead_hour_penalty"]) * min(24.0, max(0.0, lead_hours))
    low_penalty = float(config["low_completeness_penalty"]) * max(0.0, 1.0 - completeness)
    multiplier = float(assumptions["sensitivity_multiplier"].get(sensitivity, 1.0))
    return (lead_penalty + low_penalty) * multiplier


def plan_routines(
    routines: Sequence[dict[str, Any]],
    members: Sequence[dict[str, Any]],
    hours: Sequence[HourPoint],
    breakpoints: dict[str, Any],
    assumptions: dict[str, Any],
    completeness: float,
    min_improvement: float,
    now: datetime | None = None,
    timezone: str | ZoneInfo | None = None,
) -> list[ShiftDecision]:
    member_map = {str(member["id"]): member for member in members}
    return [
        plan_routine(
            routine,
            member_map.get(
                str(routine["member_id"]), {"id": routine["member_id"], "age_band": "adult"}
            ),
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
