"""Private helpers for AQI window labels and window end instants."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from zoneinfo import ZoneInfo

from app.domain.models import HourPoint
from app.domain.time_windows import as_utc, format_clock


def _window_label(
    hours: Sequence[HourPoint], zone: ZoneInfo, prefix: str, end_moment: datetime | None = None
) -> str:
    """Build a localized label for an AQI averaging window."""
    moment = end_moment if end_moment is not None else (hours[-1].timestamp if hours else None)
    if moment is None:
        return f"{prefix} unavailable"
    return f"{prefix} to {format_clock(moment, zone)}"


def _window_end(
    window: Sequence[HourPoint], now: datetime | None, zone: ZoneInfo
) -> datetime | None:
    """Return the instant at which an AQI averaging window ends."""
    if now is not None:
        return as_utc(now).astimezone(zone).replace(minute=0, second=0, microsecond=0)
    return window[-1].timestamp if window else None
