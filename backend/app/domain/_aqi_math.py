"""Pure CPCB-style AQI interpolation and category helpers."""

from __future__ import annotations

import math
from collections.abc import Sequence

from app.domain.config_records import BandConfig, CategoryConfig


def tail_mean(values: Sequence[float | None], hours: int, minimum: int) -> float | None:
    """Return the mean of the last ``hours`` values if at least ``minimum`` are present."""
    window = [value for value in values[-hours:] if value is not None]
    return sum(window) / len(window) if len(window) >= minimum else None


def interpolate(concentration: float, bands: Sequence[BandConfig]) -> int:
    """Linear interpolation using truncated concentrations, per CPCB methodology."""
    value = math.floor(concentration)
    for band in bands:
        low = band["conc_low"]
        high = band["conc_high"]
        aqi_low = band["aqi_low"]
        if high is None and value >= low:
            return int(aqi_low)
        if high is not None and value <= high:
            span = high - low
            if span <= 0:
                return int(aqi_low)
            fraction = (value - low) / span
            return round(aqi_low + fraction * (band["aqi_high"] - aqi_low))
    return int(bands[-1]["aqi_high"])


def uses_open_band(concentration: float, bands: Sequence[BandConfig]) -> bool:
    """Return whether a truncated concentration reaches the final open-ended band."""
    value = math.floor(concentration)
    return any(band["conc_high"] is None and value >= band["conc_low"] for band in bands)


def category_for(value: int, categories: Sequence[CategoryConfig]) -> tuple[str, str]:
    """Return the name and code for an AQI value, falling back to the last category."""
    for category in categories:
        if category["min"] <= value <= category["max"]:
            return category["name"], category["code"]
    return categories[-1]["name"], categories[-1]["code"]
