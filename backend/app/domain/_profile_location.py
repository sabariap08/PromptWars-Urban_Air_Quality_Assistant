"""Deterministic location parsing for free-text household profiles."""

from __future__ import annotations

import re
from collections.abc import Sequence

from app.domain._profile_common import _mapping, _number
from app.domain.time_windows import resolve_timezone

LOCATION_PART_COUNT = 3
TIMEZONE_PART_INDEX = 3
MAX_NAME_LENGTH = 120
MIN_LATITUDE = -90.0
MAX_LATITUDE = 90.0
MIN_LONGITUDE = -180.0
MAX_LONGITUDE = 180.0


def _location_from_mapping(mapping: dict[str, str]) -> tuple[str, float, float, str | None] | None:
    name = mapping.get("display_name") or mapping.get("name")
    if name is None:
        return None
    latitude = _number(mapping.get("lat"))
    longitude = _number(mapping.get("lon"))
    if latitude is None or longitude is None:
        return None
    return name, latitude, longitude, mapping.get("timezone")


def _location_from_parts(parts: Sequence[str]) -> tuple[str, float, float, str | None] | None:
    if len(parts) < LOCATION_PART_COUNT:
        return None
    latitude = _number(parts[1])
    longitude = _number(parts[2])
    if latitude is None or longitude is None:
        return None
    timezone = parts[TIMEZONE_PART_INDEX].strip() if len(parts) > TIMEZONE_PART_INDEX else None
    return parts[0].strip(), latitude, longitude, timezone


def _parse_location(text: str) -> tuple[dict[str, object] | None, list[str]]:
    parsed = _location_from_mapping(_mapping(text))
    if parsed is None:
        parts = [part.strip() for part in re.split(r"[,|]+", text) if part.strip()]
        parsed = _location_from_parts(parts)
    if parsed is None:
        return None, ["Location needs a name and latitude/longitude"]
    return _location_result(parsed)


def _location_result(
    parsed: tuple[str, float, float, str | None],
) -> tuple[dict[str, object] | None, list[str]]:
    name, latitude, longitude, timezone_text = parsed
    warnings: list[str] = []
    zone = timezone_text.strip() if timezone_text else None
    if zone:
        _, _, warning = resolve_timezone(zone)
        if warning:
            warnings.append("Timezone was not recognized; defaulted")
            zone = None
    if not _valid_location(name, latitude, longitude):
        return None, [*warnings, "Location values are outside the accepted range"]
    return {"display_name": name, "lat": latitude, "lon": longitude, "timezone": zone}, warnings


def _valid_location(name: str, latitude: float, longitude: float) -> bool:
    return (
        bool(name)
        and len(name) <= MAX_NAME_LENGTH
        and (
            MIN_LATITUDE <= latitude <= MAX_LATITUDE and MIN_LONGITUDE <= longitude <= MAX_LONGITUDE
        )
    )
