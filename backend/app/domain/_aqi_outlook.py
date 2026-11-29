"""Outlook horizon labels and the winter-smog lingering indicator."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.domain._aqi_category import pm25_category_code
from app.domain.config_records import BreakpointsConfig
from app.domain.models import HourPoint
from app.domain.time_windows import format_clock

LINGERING_CODES = {"poor", "very_poor", "severe"}
MIN_LINGERING_HOURS = 3
MORNING_START_HOUR = 6
MORNING_END_HOUR = 12


def horizon_labels(
    hours: Sequence[HourPoint], zone: ZoneInfo, reference: datetime
) -> tuple[str, str | None]:
    """Return the generic horizon and an explicit tomorrow-morning label when applicable."""
    if not hours:
        return "next 24 h", None
    base = (
        f"next 24 h from {format_clock(hours[0].timestamp, zone)} "
        f"to {format_clock(hours[-1].timestamp, zone)}"
    )
    tomorrow = reference.astimezone(zone).date() + timedelta(days=1)
    morning = [
        point
        for point in hours
        if point.timestamp.astimezone(zone).date() == tomorrow
        and MORNING_START_HOUR <= point.timestamp.astimezone(zone).hour < MORNING_END_HOUR
    ]
    if not morning:
        return base, None
    end = morning[-1].timestamp + timedelta(hours=1)
    explicit = (
        f"tomorrow morning {format_clock(morning[0].timestamp, zone)} to {format_clock(end, zone)}"
    )
    return base, explicit


def _lingering_codes(hours: Sequence[HourPoint], breakpoints: BreakpointsConfig) -> list[str]:
    codes = []
    for point in hours:
        value = point.values.get("pm2_5")
        if value is not None:
            codes.append(pm25_category_code(value, breakpoints))
    return codes


def lingering_indicator(codes: Sequence[str]) -> tuple[int | None, str | None]:
    """Return the longest poor-or-worse run and a bounded winter-smog note."""
    current = 0
    longest = 0
    for code in codes:
        if code in LINGERING_CODES:
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    if longest < MIN_LINGERING_HOURS:
        return None, None
    note = (
        "Winter-smog context: modeled poor-or-worse air persists for up to "
        f"{longest} hours in the next 24 h."
    )
    return longest, note


def winter_smog_indicator(
    hours: Sequence[HourPoint], breakpoints: BreakpointsConfig
) -> tuple[int | None, str | None]:
    """Return the lingering-smog hours and note for future hourly points."""
    return lingering_indicator(_lingering_codes(hours, breakpoints))
