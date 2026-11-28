"""Scoring helpers for routine planning."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import cast
from zoneinfo import ZoneInfo

from app.domain.aqi import category_for, interpolate
from app.domain.exposure import exposure_range
from app.domain.models import HourPoint, Range
from app.domain.time_windows import as_utc, resolve_timezone, split_windows

SENSITIVE_CODES = {"poor", "very_poor", "severe"}
CAP_CODES = {"very_poor", "severe"}


def zone_for(timezone: str | ZoneInfo | None) -> ZoneInfo:
    """Return the requested timezone or UTC for scoring when none is supplied."""
    if timezone is None:
        return ZoneInfo("UTC")
    if isinstance(timezone, ZoneInfo):
        return timezone
    return resolve_timezone(timezone)[0]


def reference_now(hours: Sequence[HourPoint], now: datetime | None) -> datetime:
    """Return a reference instant from ``now``, the first hour, or the epoch."""
    if now is not None:
        return as_utc(now)
    if hours:
        return as_utc(hours[0].timestamp)
    return datetime(1970, 1, 1, tzinfo=UTC)


def split_future(
    hours: Sequence[HourPoint], now: datetime | None, zone: ZoneInfo
) -> tuple[datetime, Sequence[HourPoint]]:
    """Return the reference instant and future hourly points in the local zone."""
    current = reference_now(hours, now)
    _, future = split_windows(hours, current, zone)
    return current, future


def pm_category(mean_pm: float, breakpoints: dict[str, object]) -> str:
    """Return the AQI category code for a mean PM2.5 value."""
    pollutants = cast(dict[str, object], breakpoints["pollutants"])
    pm25 = cast(dict[str, object], pollutants["pm2_5"])
    bands = cast(list[dict[str, object]], pm25["bands"])
    categories = cast(list[dict[str, object]], breakpoints["categories"])
    return category_for(interpolate(mean_pm, bands), categories)[1]


def sensitivity_key(member: dict[str, object]) -> str:
    """Return the sensitivity group for a member, preferring an explicit flag."""
    if member.get("sensitive"):
        return "sensitive"
    return str(member.get("age_band", "adult"))


def member_label(member: dict[str, object]) -> str:
    """Return a readable member label used in recommendation text."""
    return f"member {member['id']} ({member.get('age_band', 'adult')})"


def uncertainty_for(
    _hours: Sequence[HourPoint],
    assumptions: dict[str, object],
    completeness: float,
    sensitivity: str,
    lead_hours: float = 0.0,
) -> float:
    """Return an uncertainty penalty from completeness, lead time, and sensitivity."""
    config = cast(dict[str, object], assumptions["uncertainty"])
    lead_penalty = float(cast(float, config["lead_hour_penalty"])) * min(24.0, max(0.0, lead_hours))
    low_penalty = float(cast(float, config["low_completeness_penalty"])) * max(
        0.0, 1.0 - completeness
    )
    sensitivity_values = cast(dict[str, float], assumptions["sensitivity_multiplier"])
    multiplier = float(sensitivity_values.get(sensitivity, 1.0))
    return (lead_penalty + low_penalty) * multiplier


def exposure_for(
    routine: dict[str, object],
    pm_mean: float,
    assumptions: dict[str, object],
    sensitivity: str,
) -> Range:
    """Return the relative exposure range for a routine at a given PM2.5 mean."""
    duration_h = float(cast(float | int | str, routine["duration_min"])) / 60
    result = exposure_range(
        pm_mean,
        duration_h,
        cast(str, routine["activity"]),
        cast(str, routine.get("mode", "outdoor")),
        assumptions,
        sensitivity,
    )
    return result.index


def action_for(
    improvement: float,
    uncertainty: float,
    category: str,
    member: dict[str, object],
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
