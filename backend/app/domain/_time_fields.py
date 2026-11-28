"""Shared time-window helpers used by pure domain modules."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from app.domain.models import HourPoint
from app.domain.time_windows import as_utc, resolve_timezone, split_windows


def zone_for(timezone: str | ZoneInfo | None) -> ZoneInfo:
    """Return the requested timezone or UTC when none is supplied."""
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
