"""Pure CPCB-style AQI interpolation and category helpers."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import cast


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
            return round(aqi_low + fraction * (cast(float, band["aqi_high"]) - aqi_low))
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
