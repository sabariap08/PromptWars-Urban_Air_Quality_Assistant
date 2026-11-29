"""Private deterministic sample forecast generation for the air service."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import TypedDict
from zoneinfo import ZoneInfo

from app.domain._variables import AIR_VARIABLES, WEATHER_VARIABLES
from app.domain.time_windows import local_iso

AIR_KEYS = AIR_VARIABLES
WEATHER_KEYS = WEATHER_VARIABLES


def sample_hour_values(stamp: datetime) -> dict[str, float]:
    """Compute deterministic pollutant and weather values for one local hour.

    Args:
        stamp: Local timestamp whose hour drives the daily cycle.

    Returns:
        Mapping of variable names to rounded synthetic values.

    """
    daily = math.cos((stamp.hour - 15) * math.pi / 12)
    pm25 = max(25.0, 105.0 + 65.0 * daily)
    return {
        "pm2_5": round(pm25, 1),
        "pm10": round(pm25 * 1.08, 1),
        "nitrogen_dioxide": round(35 + 25 * daily, 1),
        "sulphur_dioxide": round(22 + 15 * daily, 1),
        "ozone": round(max(2.0, 30 + 45 * -daily), 1),
        "carbon_monoxide": round(900 + 700 * daily, 1),
        "temperature_2m": round(10 + 6 * -daily, 1),
        "relative_humidity_2m": round(min(95, 65 + 20 * daily), 1),
        "wind_speed_10m": round(max(0.5, 4 - 2 * daily), 1),
        "boundary_layer_height": round(max(20, 500 + 350 * -daily), 1),
    }


class SamplePayload(TypedDict):
    """Provider-shaped synthetic data used only as a labeled demo fallback."""

    air: dict[str, object]
    weather: dict[str, object]
    location: dict[str, float]


def build_sample_payload(
    lat: float, lon: float, zone: ZoneInfo, reference: datetime
) -> SamplePayload:
    """Build a clearly labeled synthetic forecast around a UTC reference instant.

    Args:
        lat: Requested latitude included in the sample location.
        lon: Requested longitude included in the sample location.
        zone: Resolved timezone used for local hourly labels.
        reference: UTC instant anchoring the 48-hour sample window.

    Returns:
        JSON-safe payload with ``air``, ``weather`` and ``location`` sections.

    """
    start = reference.astimezone(zone).replace(minute=0, second=0, microsecond=0) - timedelta(
        hours=23
    )
    times: list[str] = []
    values: dict[str, list[float]] = {key: [] for key in AIR_KEYS + WEATHER_KEYS}
    for offset in range(48):
        stamp = start + timedelta(hours=offset)
        times.append(local_iso(stamp, zone))
        for key, value in sample_hour_values(stamp).items():
            values[key].append(value)
    air: dict[str, object] = {"hourly": {"time": times, **{key: values[key] for key in AIR_KEYS}}}
    weather: dict[str, object] = {
        "hourly": {"time": times, **{key: values[key] for key in WEATHER_KEYS}}
    }
    return {"air": air, "weather": weather, "location": {"lat": lat, "lon": lon}}
