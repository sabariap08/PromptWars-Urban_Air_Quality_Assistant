"""Indoor source audit and a clearly labeled ventilation heuristic."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.domain._aqi_category import pm25_category_code as category_code
from app.domain._time_fields import reference_now, zone_for
from app.domain.config_records import (
    BreakpointsConfig,
    IndoorRuleConfig,
    IndoorRulesConfig,
    IndoorScoringConfig,
    IndoorTriggerConfig,
)
from app.domain.models import HourPoint, IndoorFix, VentWindow
from app.domain.numeric import prefix_sums
from app.domain.records import HousingRecord
from app.domain.time_windows import format_local, split_windows

HEURISTIC_LABEL = "Heuristic based on modeled outdoor data; not an indoor measurement."
MIN_VENTILATION_HOURS = 24


def matches_trigger(housing: HousingRecord, trigger: IndoorTriggerConfig) -> bool:
    """Return whether housing values satisfy a rule trigger's equals/in condition."""
    mapping: dict[str, object] = dict(housing)
    actual = mapping.get(trigger["field"])
    if "equals" in trigger:
        return bool(actual == trigger["equals"])
    return bool(actual in trigger.get("in", []))


def fix_score(rule: IndoorRuleConfig, scoring: IndoorScoringConfig) -> int:
    """Return a rule's weighted score from benefit, cost, effort, and evidence tiers."""
    return int(
        scoring["benefit"].get(rule["benefit"], 1) * 10
        + scoring["cost_tier"].get(rule["cost_tier"], 0) * 3
        + scoring["effort"].get(rule["effort"], 0) * 2
        + scoring["evidence_level"].get(rule["evidence_level"], 0)
    )


def audit_indoor(housing: HousingRecord, rules: IndoorRulesConfig) -> list[IndoorFix]:
    """Rank triggered rules by benefit, then cost, then effort, then evidence."""
    scoring = rules["scoring"]
    triggered = [rule for rule in rules["rules"] if matches_trigger(housing, rule["trigger"])]
    triggered.sort(key=lambda rule: fix_score(rule, scoring), reverse=True)
    return [_indoor_fix(rule, scoring) for rule in triggered]


def _indoor_fix(rule: IndoorRuleConfig, scoring: IndoorScoringConfig) -> IndoorFix:
    return IndoorFix(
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


def _category_rank(code: str, breakpoints: BreakpointsConfig) -> int:
    codes = [category["code"] for category in breakpoints["categories"]]
    return codes.index(code) if code in codes else len(codes)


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
    breakpoints: BreakpointsConfig,
    max_code: str = "moderate",
    now: datetime | None = None,
    timezone: str | ZoneInfo | None = None,
) -> VentWindow | None:
    """Pick the cleanest one-hour future window for brief ventilation."""
    zone = zone_for(timezone)
    current = reference_now(hours, now)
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
