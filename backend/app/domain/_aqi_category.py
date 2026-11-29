"""Shared PM2.5 category lookup used by ventilation and planner scoring."""

from __future__ import annotations

from app.domain._aqi_math import category_for, interpolate
from app.domain.config_records import BreakpointsConfig


def pm25_category_code(mean_pm: float, breakpoints: BreakpointsConfig) -> str:
    """Return the category code for a mean PM2.5 value and breakpoint tables."""
    pm25 = breakpoints["pollutants"]["pm2_5"]
    return category_for(interpolate(mean_pm, pm25["bands"]), breakpoints["categories"])[1]
