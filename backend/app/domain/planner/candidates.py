"""Candidate generation helpers for routine planning."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from app.domain.models import HourPoint
from app.domain.numeric import prefix_sums, weighted_window_mean
from app.domain.records import RoutineRecord
from app.domain.time_windows import hour_offset, next_occurrence

STEP_MINUTES = 30


def clock_to_hours(value: str) -> float:
    """Convert an ``HH:MM`` clock string to fractional hours; malformed input raises."""
    hour, minute = value.split(":", maxsplit=1)
    return int(hour) + int(minute) / 60


def _clock(hours: float) -> str:
    total = int(hours) % 24
    minutes = round((hours - int(hours)) * 60)
    return f"{total:02d}:{minutes:02d}"


def candidate_starts(window_start: str, window_end: str, duration_min: float) -> list[str]:
    """Return 30-minute feasible starts inside a clock window, wrapping past midnight."""
    start, end = clock_to_hours(window_start), clock_to_hours(window_end)
    if end < start:
        end += 24
    result: list[str] = []
    cursor = start
    duration_h = duration_min / 60
    while cursor + duration_h <= end + 1e-9:
        result.append(_clock(cursor))
        cursor += STEP_MINUTES / 60
    return result


def pm_series(hours: Sequence[HourPoint]) -> list[float]:
    """Return PM2.5 values with gaps filled by the observed mean for scoring."""
    values = [point.values.get("pm2_5") for point in hours]
    observed = [value for value in values if value is not None]
    fill = sum(observed) / max(1, len(observed))
    return [value if value is not None else fill for value in values]


@dataclass(frozen=True)
class ScoreContext:
    """Shared forecast context for scoring one candidate start."""

    hours: Sequence[HourPoint]
    current: datetime
    zone: ZoneInfo
    values: Sequence[float]
    sums: Sequence[float]
    duration_h: float


def _score_start(start: str, context: ScoreContext) -> tuple[str, datetime, float]:
    occurrence = next_occurrence(start, context.current, context.zone)
    offset = hour_offset(context.hours, occurrence, context.zone)
    mean = weighted_window_mean(context.values, offset, context.duration_h, context.sums)
    return (start, occurrence, mean)


def scored_candidates(
    routine: RoutineRecord,
    hours: Sequence[HourPoint],
    current: datetime,
    zone: ZoneInfo,
) -> list[tuple[str, datetime, float]]:
    """Return each candidate start with its next occurrence and whole-window mean."""
    values = pm_series(hours)
    sums = prefix_sums(values)
    duration_min = routine["duration_min"]
    duration_h = float(duration_min) / 60
    starts = candidate_starts(routine["window_start"], routine["window_end"], float(duration_min))
    usual = routine["usual_start"]
    if usual not in starts:
        starts.append(usual)
    context = ScoreContext(hours, current, zone, values, sums, duration_h)
    return [_score_start(start, context) for start in starts]
