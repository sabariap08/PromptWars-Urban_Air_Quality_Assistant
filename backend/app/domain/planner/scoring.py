"""Scoring helpers for routine planning."""

from __future__ import annotations

from collections.abc import Sequence

from app.domain._aqi_category import pm25_category_code as pm_category
from app.domain._time_fields import reference_now, split_future, zone_for
from app.domain.config_records import ExposureConfig
from app.domain.exposure import ExposureContext, exposure_range
from app.domain.models import HourPoint, Range
from app.domain.records import MemberRecord, RoutineRecord

__all__ = [
    "action_for",
    "exposure_for",
    "member_label",
    "pm_category",
    "reference_now",
    "sensitivity_key",
    "split_future",
    "uncertainty_for",
    "zone_for",
]

SENSITIVE_CODES = {"poor", "very_poor", "severe"}
CAP_CODES = {"very_poor", "severe"}


def sensitivity_key(member: MemberRecord) -> str:
    """Return the sensitivity group for a member, preferring an explicit flag."""
    if member.get("sensitive"):
        return "sensitive"
    return member.get("age_band", "adult")


def member_label(member: MemberRecord) -> str:
    """Return a readable member label used in recommendation text."""
    return f"member {member['id']} ({member.get('age_band', 'adult')})"


def uncertainty_for(
    _hours: Sequence[HourPoint],
    assumptions: ExposureConfig,
    completeness: float,
    sensitivity: str,
    lead_hours: float = 0.0,
) -> float:
    """Return an uncertainty penalty from completeness, lead time, and sensitivity."""
    config = assumptions["uncertainty"]
    lead_penalty = config["lead_hour_penalty"] * min(24.0, max(0.0, lead_hours))
    low_penalty = config["low_completeness_penalty"] * max(0.0, 1.0 - completeness)
    multiplier = assumptions["sensitivity_multiplier"].get(sensitivity, 1.0)
    return (lead_penalty + low_penalty) * multiplier


def exposure_for(
    routine: RoutineRecord,
    pm_mean: float,
    assumptions: ExposureConfig,
    sensitivity: str,
) -> Range:
    """Return the relative exposure range for a routine at a given PM2.5 mean."""
    duration_h = routine["duration_min"] / 60
    context = ExposureContext(assumptions, sensitivity)
    result = exposure_range(
        pm_mean,
        duration_h,
        routine["activity"],
        routine.get("mode", "outdoor"),
        context,
    )
    return result.index


def action_for(
    improvement: float,
    uncertainty: float,
    category: str,
    member: MemberRecord,
    min_improvement: float,
) -> tuple[str, str]:
    """Return an action and reason, preferring indoor for capped or sensitive cases."""
    sensitive = member.get("sensitive", False) or member.get("age_band") in {"child", "elderly"}
    if category in CAP_CODES or (category in SENSITIVE_CODES and sensitive):
        return (
            "indoor",
            f"Best outdoor window is {category}; choose an indoor or shorter alternative.",
        )
    if improvement >= min_improvement and improvement > uncertainty:
        return (
            "shift",
            f"About {improvement:.0%} lower modeled exposure across the whole activity.",
        )
    return (
        "keep",
        "Modeled improvement is smaller than the uncertainty band; keep the usual time.",
    )
