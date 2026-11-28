"""Pure local-time window helpers using only datetime and zoneinfo."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.domain.models import HourPoint

DEFAULT_TIMEZONE = "Asia/Kolkata"


def resolve_timezone(value: str | None) -> tuple[ZoneInfo, bool, str | None]:
    """Resolve an IANA timezone, falling back with a warning when invalid."""
    name = value or DEFAULT_TIMEZONE
    try:
        zone = ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, TypeError, OSError):
        warning = f"Invalid IANA timezone {value!r}; using {DEFAULT_TIMEZONE}."
        return ZoneInfo(DEFAULT_TIMEZONE), True, warning
    return zone, value is None, None


def as_utc(moment: datetime) -> datetime:
    """Return a datetime in UTC, assuming UTC when the input is naive."""
    if moment.tzinfo is None:
        return moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC)


def parse_zoned_timestamp(raw: object, zone: ZoneInfo) -> datetime | None:
    """Parse a timestamp into UTC, interpreting naive values in ``zone``."""
    try:
        parsed = datetime.fromisoformat(str(raw))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=zone)
    return parsed.astimezone(UTC)


def split_windows(
    hours: Sequence[HourPoint], now: datetime, zone: ZoneInfo
) -> tuple[list[HourPoint], list[HourPoint]]:
    """Split hourly points into the past 24 hours and next 24 local hours."""
    current_hour = as_utc(now).astimezone(zone).replace(minute=0, second=0, microsecond=0)
    cutoff = current_hour - timedelta(hours=24)
    past: list[HourPoint] = []
    future: list[HourPoint] = []
    for point in hours:
        local_hour = point.timestamp.astimezone(zone).replace(minute=0, second=0, microsecond=0)
        if cutoff < local_hour <= current_hour:
            past.append(point)
        elif local_hour > current_hour:
            future.append(point)
    return past[-24:], future[:24]


def _local_candidate(day: date, hour: int, minute: int, zone: ZoneInfo) -> datetime:
    naive = datetime.combine(day, time(hour, minute))
    aware = naive.replace(tzinfo=zone)
    adjusted = aware.astimezone(UTC).astimezone(zone)
    return adjusted if adjusted.replace(tzinfo=None) != naive else aware


def next_occurrence(clock: str, now: datetime, zone: ZoneInfo) -> datetime:
    """Return the next future occurrence of a local ``HH:MM`` clock time."""
    hour_text, minute_text = clock.split(":", maxsplit=1)
    hour, minute = int(hour_text), int(minute_text)
    local_now = as_utc(now).astimezone(zone).replace(second=0, microsecond=0)
    candidate = _local_candidate(local_now.date(), hour, minute, zone)
    if candidate <= local_now:
        candidate = _local_candidate(local_now.date() + timedelta(days=1), hour, minute, zone)
    return candidate


def hour_offset(hours: Sequence[HourPoint], moment: datetime, _zone: ZoneInfo) -> float:
    """Return non-negative hours from the first forecast hour to ``moment``."""
    if not hours:
        return 0.0
    origin = hours[0].timestamp.astimezone(UTC)
    target = as_utc(moment)
    return max(0.0, (target - origin).total_seconds() / 3600)


def format_clock(moment: datetime, zone: ZoneInfo) -> str:
    """Format a moment as local ``HH:MM`` with the timezone abbreviation."""
    return f"{moment.astimezone(zone):%H:%M %Z}"


def format_local(moment: datetime, zone: ZoneInfo) -> str:
    """Format a moment as a local date and time with its abbreviation."""
    return f"{moment.astimezone(zone):%Y-%m-%d %H:%M %Z}"


def local_iso(moment: datetime, zone: ZoneInfo) -> str:
    """Return a local ISO 8601 representation of a moment."""
    return moment.astimezone(zone).isoformat()


def abbreviation(moment: datetime, zone: ZoneInfo) -> str:
    """Return the local timezone abbreviation for a moment."""
    return moment.astimezone(zone).strftime("%Z")
