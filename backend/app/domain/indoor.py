"""Indoor source audit and a clearly labeled ventilation heuristic."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.domain.aqi import category_for, interpolate
from app.domain.models import HourPoint, IndoorFix, VentWindow
from app.domain.numeric import prefix_sums
from app.domain.time_windows import as_utc, format_local, resolve_timezone, split_windows

HEURISTIC_LABEL = "Heuristic based on modeled outdoor data; not an indoor measurement."


def matches_trigger(housing: dict[str, Any], trigger: dict[str, Any]) -> bool:
    actual = housing.get(trigger["field"])
    if "equals" in trigger:
        return bool(actual == trigger["equals"])
    return bool(actual in trigger.get("in", []))


def fix_score(rule: dict[str, Any], scoring: dict[str, Any]) -> int:
    weights = scoring["benefit"]
    cost = scoring["cost_tier"]
    effort = scoring["effort"]
    evidence = scoring["evidence_level"]
    return int(
        weights.get(rule["benefit"], 1) * 10
        + cost.get(rule["cost_tier"], 0) * 3
        + effort.get(rule["effort"], 0) * 2
        + evidence.get(rule["evidence_level"], 0)
    )


def audit_indoor(housing: dict[str, Any], rules: dict[str, Any]) -> list[IndoorFix]:
    """Rank triggered rules by benefit, then cost, then effort, then evidence."""
    scoring = rules["scoring"]
    triggered = [rule for rule in rules["rules"] if matches_trigger(housing, rule["trigger"])]
    triggered.sort(key=lambda rule: fix_score(rule, scoring), reverse=True)
    return [
        IndoorFix(
            rule_id=rule["rule_id"],
            recommendation=rule["recommendation"],
            score=fix_score(rule, scoring),
            benefit=rule["benefit"],
            cost_tier=rule["cost_tier"],
            effort=rule["effort"],
            evidence_level=rule["evidence_level"],
            source=rule["source"],
            caveat=rule["caveat"],
        )
        for rule in triggered
    ]


def category_code(mean_pm: float, breakpoints: dict[str, Any]) -> str:
    bands = breakpoints["pollutants"]["pm2_5"]["bands"]
    return category_for(interpolate(mean_pm, bands), breakpoints["categories"])[1]


def _category_rank(code: str, breakpoints: dict[str, Any]) -> int:
    codes = [str(category["code"]) for category in breakpoints["categories"]]
    return codes.index(code) if code in codes else len(codes)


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


def window_scheduler(
    hours: Sequence[HourPoint],
    breakpoints: dict[str, Any],
    max_code: str = "moderate",
    now: datetime | None = None,
    timezone: str | ZoneInfo | None = None,
) -> VentWindow | None:
    """Pick the cleanest one-hour future window for brief ventilation."""
    zone = _zone_for(timezone)
    current = _reference_now(hours, now)
    _, future = split_windows(hours, current, zone)
    values = [point.values.get("pm2_5") for point in future]
    if len(values) < 24 or any(value is None for value in values):
        return None
    numeric = [float(value) for value in values if value is not None]
    sums = prefix_sums(numeric)
    means = [(sums[index + 1] - sums[index], index) for index in range(len(numeric))]
    mean_pm, index = min(means)
    start = future[index].timestamp
    end = start + timedelta(hours=1)
    code = category_code(mean_pm, breakpoints)
    permitted = _category_rank(code, breakpoints) <= _category_rank(max_code, breakpoints)
    advice = (
        f"Briefly ventilate around {format_local(start, zone)}-{format_local(end, zone)}."
        if permitted
        else "Keep windows closed through the forecast peak; use filtered indoor air instead."
    )
    return VentWindow(
        start=format_local(start, zone),
        end=format_local(end, zone),
        mean_pm25=round(mean_pm, 1),
        category_code=code,
        advice=f"{HEURISTIC_LABEL} {advice}",
    )
