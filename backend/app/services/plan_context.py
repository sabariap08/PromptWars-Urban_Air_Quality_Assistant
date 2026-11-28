"""Typed helpers for forecast hours, confidence and staleness checks."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast

from app.domain.models import HourPoint
from app.domain.time_windows import as_utc
from app.domain.validation import parse_timestamp


def hours_from_payload(payload: dict[str, object]) -> list[HourPoint]:
    """Convert forecast hour dictionaries into valid hourly points, skipping bad times.

    Args:
        payload: Enriched forecast payload containing an ``hours`` list.

    Returns:
        Parsed hourly points with numeric pollutant values.

    """
    points: list[HourPoint] = []
    for hour in cast(list[dict[str, object]], payload["hours"]):
        timestamp = parse_timestamp(hour["timestamp"])
        if timestamp is None:
            continue
        values = {key: hour.get(key) for key in hour if key not in {"timestamp", "suspect"}}
        points.append(
            HourPoint(
                timestamp=timestamp,
                values=values,
                suspect=cast(list[str], hour.get("suspect", [])),
            )
        )
    return points


def mean_pm(hours: list[HourPoint]) -> float:
    """Return mean PM2.5 across available forecast hours, or zero.

    Args:
        hours: Parsed hourly forecast points.

    Returns:
        Mean PM2.5 value, or ``0.0`` when no values are present.

    """
    values = [point.values.get("pm2_5") for point in hours if point.values.get("pm2_5") is not None]
    return sum(value for value in values if value is not None) / len(values) if values else 0.0


def reference_time(
    hours: list[HourPoint], forecast: dict[str, object], now: datetime | None
) -> datetime:
    """Resolve the UTC instant used for deterministic planning.

    Args:
        hours: Parsed hourly forecast points used as a last resort.
        forecast: Enriched forecast payload containing ``fetched_at``.
        now: Optional explicit reference time.

    Returns:
        The selected UTC reference time.

    """
    if now is not None:
        return as_utc(now)
    fetched = parse_timestamp(forecast["fetched_at"])
    if fetched is not None:
        return fetched
    return hours[-1].timestamp if hours else datetime.now(UTC)


def is_low_confidence(
    forecast: dict[str, object], aqi_value: int | None, min_completeness: float
) -> bool:
    """Check whether forecast completeness or AQI coverage is insufficient.

    Args:
        forecast: Enriched forecast payload.
        aqi_value: Computed AQI value, or None when unavailable.
        min_completeness: Minimum acceptable completeness fraction.

    Returns:
        True when the forecast should be marked low confidence.

    """
    return cast(float, forecast["completeness"]) < min_completeness or aqi_value is None


def is_stale(forecast: dict[str, object], ttl_seconds: float) -> bool:
    """Check whether a forecast exceeds its configured freshness window.

    Args:
        forecast: Enriched forecast payload containing ``fetched_at``.
        ttl_seconds: Maximum acceptable age in seconds.

    Returns:
        True when the timestamp is missing, invalid or too old.

    """
    fetched = parse_timestamp(forecast["fetched_at"])
    if fetched is None:
        return True
    try:
        age = (datetime.now(UTC) - fetched).total_seconds()
    except (TypeError, ValueError):
        return True
    return age > ttl_seconds
