"""Indoor source audit and a clearly labeled ventilation heuristic."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import cast
from zoneinfo import ZoneInfo

from app.domain.aqi import category_for, interpolate
from app.domain.models import HourPoint, IndoorFix, VentWindow
from app.domain.numeric import prefix_sums
from app.domain.time_windows import as_utc, format_local, resolve_timezone, split_windows

HEURISTIC_LABEL = "Heuristic based on modeled outdoor data; not an indoor measurement."
MIN_VENTILATION_HOURS = 24


def matches_trigger(housing: dict[str, object], trigger: dict[str, object]) -> bool:
    """Return whether housing values satisfy a rule trigger's equals/in condition."""
    actual = housing.get(cast(str, trigger["field"]))
    if "equals" in trigger:
        return bool(actual == trigger["equals"])
    return bool(actual in cast(list[object], trigger.get("in", [])))


def fix_score(rule: dict[str, object], scoring: dict[str, object]) -> int:
    """Return a rule's weighted score from benefit, cost, effort, and evidence tiers."""
    weights = cast(dict[str, object], scoring["benefit"])
    cost = cast(dict[str, object], scoring["cost_tier"])
    effort = cast(dict[str, object], scoring["effort"])
    evidence = cast(dict[str, object], scoring["evidence_level"])
    return int(
        cast(float, weights.get(cast(str, rule["benefit"]), 1)) * 10
        + cast(float, cost.get(cast(str, rule["cost_tier"]), 0)) * 3
        + cast(float, effort.get(cast(str, rule["effort"]), 0)) * 2
        + cast(float, evidence.get(cast(str, rule["evidence_level"]), 0))
    )


def audit_indoor(housing: dict[str, object], rules: dict[str, object]) -> list[IndoorFix]:
    """Rank triggered rules by benefit, then cost, then effort, then evidence."""
    scoring = cast(dict[str, object], rules["scoring"])
    rule_list = cast(list[dict[str, object]], rules["rules"])
    triggered = [
        rule
        for rule in rule_list
        if matches_trigger(housing, cast(dict[str, object], rule["trigger"]))
    ]
    triggered.sort(key=lambda rule: fix_score(rule, scoring), reverse=True)
    return [
        IndoorFix(
            rule_id=cast(str, rule["rule_id"]),
            recommendation=cast(str, rule["recommendation"]),
            score=fix_score(rule, scoring),
            benefit=cast(str, rule["benefit"]),
            cost_tier=cast(str, rule["cost_tier"]),
            effort=cast(str, rule["effort"]),
            evidence_level=cast(str, rule["evidence_level"]),
            source=cast(str, rule["source"]),
            caveat=cast(str, rule["caveat"]),
        )
        for rule in triggered
    ]


def category_code(mean_pm: float, breakpoints: dict[str, object]) -> str:
    """Return the PM2.5 category code for a mean concentration and breakpoint tables."""
    pollutants = cast(dict[str, object], breakpoints["pollutants"])
    pm25 = cast(dict[str, object], pollutants["pm2_5"])
    bands = cast(list[dict[str, object]], pm25["bands"])
    categories = cast(list[dict[str, object]], breakpoints["categories"])
    return category_for(interpolate(mean_pm, bands), categories)[1]


def _category_rank(code: str, breakpoints: dict[str, object]) -> int:
    categories = cast(list[dict[str, object]], breakpoints["categories"])
    codes = [str(category["code"]) for category in categories]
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


def _best_hour(numeric: list[float]) -> tuple[float, int]:
    sums = prefix_sums(numeric)
    means = [(sums[index + 1] - sums[index], index) for index in range(len(numeric))]
    return min(means)


def _vent_advice(start: datetime, end: datetime, zone: ZoneInfo, permitted: bool) -> str:
    if permitted:
        return f"Briefly ventilate around {format_local(start, zone)}-{format_local(end, zone)}."
    return "Keep windows closed through the forecast peak; use filtered indoor air instead."


def window_scheduler(
    hours: Sequence[HourPoint],
    breakpoints: dict[str, object],
    max_code: str = "moderate",
    now: datetime | None = None,
    timezone: str | ZoneInfo | None = None,
) -> VentWindow | None:
    """Pick the cleanest one-hour future window for brief ventilation."""
    zone = _zone_for(timezone)
    current = _reference_now(hours, now)
    _, future = split_windows(hours, current, zone)
    values = [point.values.get("pm2_5") for point in future]
    if len(values) < MIN_VENTILATION_HOURS or any(value is None for value in values):
        return None
    numeric = [float(value) for value in values if value is not None]
    mean_pm, index = _best_hour(numeric)
    start = future[index].timestamp
    end = start + timedelta(hours=1)
    code = category_code(mean_pm, breakpoints)
    permitted = _category_rank(code, breakpoints) <= _category_rank(max_code, breakpoints)
    advice = _vent_advice(start, end, zone, permitted)
    return VentWindow(
        start=format_local(start, zone),
        end=format_local(end, zone),
        mean_pm25=round(mean_pm, 1),
        category_code=code,
        advice=f"{HEURISTIC_LABEL} {advice}",
    )
