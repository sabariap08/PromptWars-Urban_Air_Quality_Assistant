"""Shared PM2.5 category lookup used by ventilation and planner scoring."""

from __future__ import annotations

from typing import cast

from app.domain._aqi_math import category_for, interpolate


def pm25_category_code(mean_pm: float, breakpoints: dict[str, object]) -> str:
    """Return the category code for a mean PM2.5 value and breakpoint tables."""
    pollutants = cast(dict[str, object], breakpoints["pollutants"])
    pm25 = cast(dict[str, object], pollutants["pm2_5"])
    bands = cast(list[dict[str, object]], pm25["bands"])
    categories = cast(list[dict[str, object]], breakpoints["categories"])
    return category_for(interpolate(mean_pm, bands), categories)[1]
