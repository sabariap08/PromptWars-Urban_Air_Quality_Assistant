"""CPCB-style indicative AQI from modeled hourly concentrations. Pure arithmetic."""

from __future__ import annotations

import math
from collections.abc import Sequence
from datetime import datetime
from typing import cast
from zoneinfo import ZoneInfo

from app.domain.models import AqiOutlook, AqiResult, HourPoint
from app.domain.numeric import clamp
from app.domain.time_windows import as_utc, format_clock, resolve_timezone, split_windows

POLLUTANT_KEYS = {
    "pm2_5": "pm2_5",
    "pm10": "pm10",
    "nitrogen_dioxide": "nitrogen_dioxide",
    "sulphur_dioxide": "sulphur_dioxide",
    "ozone": "ozone",
    "carbon_monoxide": "carbon_monoxide",
}
MIN_HOURS_24H = 16
MIN_HOURS_8H = 6
OZONE_1H_THRESHOLD = 208.0


def tail_mean(values: Sequence[float | None], hours: int, minimum: int) -> float | None:
    """Return the mean of the last ``hours`` values if at least ``minimum`` are present."""
    window = [value for value in values[-hours:] if value is not None]
    return sum(window) / len(window) if len(window) >= minimum else None


def interpolate(concentration: float, bands: Sequence[dict[str, object]]) -> int:
    """Linear interpolation using truncated concentrations, per CPCB methodology."""
    value = math.floor(concentration)
    for band in bands:
        low = cast(float, band["conc_low"])
        high = cast(float | None, band["conc_high"])
        aqi_low = cast(float, band["aqi_low"])
        if high is None and value >= low:
            return int(aqi_low)
        if high is not None and value <= high:
            span = high - low
            if span <= 0:
                return int(aqi_low)
            fraction = (value - low) / span
            return int(round(aqi_low + fraction * (cast(float, band["aqi_high"]) - aqi_low)))
    return int(cast(float, bands[-1]["aqi_high"]))


def uses_open_band(concentration: float, bands: Sequence[dict[str, object]]) -> bool:
    """Return whether a truncated concentration reaches the final open-ended band."""
    value = math.floor(concentration)
    return any(
        band["conc_high"] is None and value >= cast(float, band["conc_low"]) for band in bands
    )


def category_for(value: int, categories: Sequence[dict[str, object]]) -> tuple[str, str]:
    """Return the name and code for an AQI value, falling back to the last category."""
    for category in categories:
        if cast(int, category["min"]) <= value <= cast(int, category["max"]):
            return str(category["name"]), str(category["code"])
    return cast(str, categories[-1]["name"]), cast(str, categories[-1]["code"])


def _score(
    hours: Sequence[HourPoint], breakpoints: dict[str, object]
) -> tuple[int | None, str, str, str | None, dict[str, int], list[str]]:
    sub_indices: dict[str, int] = {}
    reasons: list[str] = []
    if not hours:
        return None, "Unavailable", "unavailable", None, sub_indices, ["no hourly data"]
    pollutants = cast(dict[str, dict[str, object]], breakpoints["pollutants"])
    for pollutant, config in pollutants.items():
        series = [point.values.get(pollutant) for point in hours]
        averaging = int(cast(int, config["averaging_hours"]))
        minimum = MIN_HOURS_24H if averaging == 24 else MIN_HOURS_8H
        concentration = tail_mean(series, averaging, minimum)
        if concentration is None:
            continue
        if pollutant == "ozone" and concentration > OZONE_1H_THRESHOLD:
            hourly = [value for value in series[-averaging:] if value is not None]
            concentration = max(hourly)
            reasons.append("Ozone above 208 ug/m3 used the 1-hour value, as in CPCB guidance.")
        if config.get("conversion") == "ug/m3 divided by 1000":
            concentration /= 1000.0
        bands = cast(list[dict[str, object]], config["bands"])
        if uses_open_band(concentration, bands):
            reasons.append(
                f"{pollutant} is above the final CPCB band; AQI is saturated at the Severe maximum."
            )
        sub_indices[pollutant] = interpolate(concentration, bands)
    pm_available = "pm2_5" in sub_indices or "pm10" in sub_indices
    if len(sub_indices) < 3 or not pm_available:
        reasons.append("fewer than three pollutants or no PM2.5/PM10")
        return None, "Unavailable", "unavailable", None, sub_indices, reasons
    dominant, value = max(sub_indices.items(), key=lambda item: item[1])
    value = int(clamp(value, 0, 500))
    categories = cast(list[dict[str, object]], breakpoints["categories"])
    name, code = category_for(value, categories)
    return value, name, code, dominant, sub_indices, reasons


def _window_label(
    hours: Sequence[HourPoint], zone: ZoneInfo, prefix: str, end_moment: datetime | None = None
) -> str:
    moment = end_moment if end_moment is not None else (hours[-1].timestamp if hours else None)
    if moment is None:
        return f"{prefix} unavailable"
    return f"{prefix} to {format_clock(moment, zone)}"


def _outlook(
    future: Sequence[HourPoint], breakpoints: dict[str, object], zone: ZoneInfo
) -> AqiOutlook | None:
    if not future:
        return None
    value, category, code, dominant, _, _ = _score(future, breakpoints)
    label = (
        f"next 24 h from {format_clock(future[0].timestamp, zone)} "
        f"to {format_clock(future[-1].timestamp, zone)}"
    )
    return AqiOutlook(
        window_label=label,
        value=value,
        category=category,
        category_code=code,
        dominant_pollutant=dominant,
    )


def compute_cpcb_style_aqi(
    hours: Sequence[HourPoint],
    breakpoints: dict[str, object],
    completeness: float = 0.0,
    now: datetime | None = None,
    timezone: str | None = None,
    include_outlook: bool = False,
) -> AqiResult:
    """Compute the worst sub-index; never claim this is a measured official AQI."""
    zone, _, _ = resolve_timezone(timezone)
    window = list(hours[-24:])
    outlook: AqiOutlook | None = None
    if now is not None:
        past, future = split_windows(hours, now, zone)
        window = past
        if include_outlook:
            outlook = _outlook(future, breakpoints, zone)
    value, category, code, dominant, sub_indices, reasons = _score(window, breakpoints)
    end_moment = (
        as_utc(now).astimezone(zone).replace(minute=0, second=0, microsecond=0)
        if now is not None
        else (window[-1].timestamp if window else None)
    )
    return AqiResult(
        value=value,
        category=category,
        category_code=code,
        dominant_pollutant=dominant,
        label=str(breakpoints["label"]),
        sub_indices=sub_indices,
        window_end=format_clock(end_moment, zone) if end_moment is not None else None,
        window_label=_window_label(window, zone, "last 24 h", end_moment),
        outlook=outlook,
        pollutants_used=len(sub_indices),
        completeness=completeness,
        reasons=reasons,
    )
