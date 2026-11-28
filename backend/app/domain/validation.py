"""Validation and normalization of provider payloads. Pure: no network or storage."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast

from app.domain.models import HourPoint, ValidationReport
from app.domain.time_windows import parse_zoned_timestamp, resolve_timezone

AIR_VARIABLES = (
    "pm2_5",
    "pm10",
    "nitrogen_dioxide",
    "sulphur_dioxide",
    "ozone",
    "carbon_monoxide",
)
WEATHER_VARIABLES = (
    "temperature_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "boundary_layer_height",
)
CEILINGS: dict[str, float] = {
    "pm2_5": 2000.0,
    "pm10": 5000.0,
    "nitrogen_dioxide": 2000.0,
    "sulphur_dioxide": 2000.0,
    "ozone": 2000.0,
    "carbon_monoxide": 50000.0,
    "relative_humidity_2m": 100.0,
    "wind_speed_10m": 200.0,
    "boundary_layer_height": 10000.0,
}


def parse_timestamp(raw: object) -> datetime | None:
    """Parse a timestamp into UTC, returning None for unparseable input."""
    try:
        parsed = datetime.fromisoformat(str(raw))
    except (TypeError, ValueError):
        return None
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)


def read_series(
    payload: dict[str, object], variables: tuple[str, ...]
) -> tuple[list[str], dict[str, list[float | None]], list[str]]:
    """Read equal-length arrays; malformed values become missing, never silently invented."""
    hourly = payload.get("hourly")
    if not isinstance(hourly, dict):
        return [], {}, ["missing hourly object"]
    raw_times = hourly.get("time")
    if not isinstance(raw_times, list) or not raw_times:
        return [], {}, ["missing time array"]
    errors: list[str] = []
    times = [str(value) for value in raw_times]
    series: dict[str, list[float | None]] = {}
    for name in variables:
        raw_values = hourly.get(name)
        if not isinstance(raw_values, list) or len(raw_values) != len(times):
            errors.append(f"invalid or unequal array for {name}")
            continue
        series[name] = [
            _clean_number(value, name, errors, times[index])
            for index, value in enumerate(raw_values)
        ]
    return times, series, errors


def _clean_number(value: object, name: str, errors: list[str], timestamp: str) -> float | None:
    if value is None:
        return None
    try:
        number = float(cast(float | int | str, value))
    except (TypeError, ValueError):
        errors.append(f"non-numeric {name} at {timestamp}")
        return None
    if number < 0:
        errors.append(f"negative {name} at {timestamp}")
        return None
    if number > CEILINGS.get(name, float("inf")):
        errors.append(f"suspect high {name} at {timestamp}")
    return number


def _air_point(
    air: dict[str, list[float | None]],
    times_len: int,
    raw_time: str,
    index: int,
    suspect: list[str],
) -> tuple[dict[str, float | None], int]:
    values: dict[str, float | None] = {}
    present = 0
    for name in AIR_VARIABLES:
        value = air.get(name, [None] * times_len)[index]
        values[name] = value
        if value is not None:
            present += 1
        if value is not None and value > CEILINGS[name]:
            suspect.append(f"{name} at {raw_time}")
    return values, present


def _weather_point(
    weather: dict[str, list[float | None]], weather_index: int | None
) -> dict[str, float | None]:
    values: dict[str, float | None] = {}
    for name in WEATHER_VARIABLES:
        series = weather.get(name, [])
        values[name] = (
            series[weather_index]
            if weather_index is not None and weather_index < len(series)
            else None
        )
    return values


def validate_forecast(
    air_payload: dict[str, object], weather_payload: dict[str, object], timezone: str | None = None
) -> ValidationReport:
    """Combine air and weather series into UTC hourly points with a completeness ratio."""
    zone, _, _ = resolve_timezone(timezone)
    times, air, air_errors = read_series(air_payload, AIR_VARIABLES)
    weather_times, weather, weather_errors = read_series(weather_payload, WEATHER_VARIABLES)
    errors = air_errors + weather_errors
    weather_by_time = {
        parse_zoned_timestamp(t, zone): index for index, t in enumerate(weather_times)
    }
    points: list[HourPoint] = []
    suspect: list[str] = []
    present = 0
    for index, raw_time in enumerate(times):
        timestamp = parse_zoned_timestamp(raw_time, zone)
        if timestamp is None:
            errors.append(f"invalid timestamp {raw_time}")
            continue
        values, found = _air_point(air, len(times), raw_time, index, suspect)
        present += found
        values.update(_weather_point(weather, weather_by_time.get(timestamp)))
        points.append(HourPoint(timestamp=timestamp, values=values))
    completeness = present / (len(points) * len(AIR_VARIABLES)) if points else 0.0
    return ValidationReport(
        hours=points, errors=errors, suspect=suspect, completeness=round(completeness, 3)
    )
