"""CPCB-style indicative AQI from modeled hourly concentrations. Pure arithmetic."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from app.domain._aqi_math import category_for, interpolate, tail_mean, uses_open_band
from app.domain._aqi_outlook import horizon_labels, winter_smog_indicator
from app.domain._aqi_windows import _window_end, _window_label
from app.domain.config_records import BreakpointsConfig, PollutantConfig
from app.domain.models import AqiOutlook, AqiResult, HourPoint
from app.domain.numeric import clamp
from app.domain.time_windows import format_clock, resolve_timezone, split_windows

__all__ = [
    "AqiOptions",
    "AqiOutlook",
    "AqiResult",
    "category_for",
    "compute_cpcb_style_aqi",
    "interpolate",
    "tail_mean",
    "uses_open_band",
]

MIN_HOURS_24H = 16
MIN_HOURS_8H = 6
HOURS_24H = 24
MIN_SUB_INDICES = 3
OZONE_1H_THRESHOLD = 208.0


def _sub_index(
    pollutant: str,
    series: list[float | None],
    config: PollutantConfig,
    reasons: list[str],
) -> int | None:
    averaging = config["averaging_hours"]
    minimum = MIN_HOURS_24H if averaging == HOURS_24H else MIN_HOURS_8H
    concentration = tail_mean(series, averaging, minimum)
    if concentration is None:
        return None
    if pollutant == "ozone" and concentration > OZONE_1H_THRESHOLD:
        hourly = [value for value in series[-averaging:] if value is not None]
        concentration = max(hourly)
        reasons.append("Ozone above 208 ug/m3 used the 1-hour value, as in CPCB guidance.")
    if config.get("conversion") == "ug/m3 divided by 1000":
        concentration /= 1000.0
    bands = config["bands"]
    if uses_open_band(concentration, bands):
        reasons.append(
            f"{pollutant} is above the final CPCB band; AQI is saturated at the Severe maximum."
        )
    return interpolate(concentration, bands)


def _score(
    hours: Sequence[HourPoint], breakpoints: BreakpointsConfig
) -> tuple[int | None, str, str, str | None, dict[str, int], list[str]]:
    sub_indices: dict[str, int] = {}
    reasons: list[str] = []
    if not hours:
        return None, "Unavailable", "unavailable", None, sub_indices, ["no hourly data"]
    pollutants = breakpoints["pollutants"]
    for pollutant, config in pollutants.items():
        series = [point.values.get(pollutant) for point in hours]
        value = _sub_index(pollutant, series, config, reasons)
        if value is not None:
            sub_indices[pollutant] = value
    pm_available = "pm2_5" in sub_indices or "pm10" in sub_indices
    if len(sub_indices) < MIN_SUB_INDICES or not pm_available:
        reasons.append("fewer than three pollutants or no PM2.5/PM10")
        return None, "Unavailable", "unavailable", None, sub_indices, reasons
    dominant, value = max(sub_indices.items(), key=lambda item: item[1])
    value = int(clamp(value, 0, 500))
    categories = breakpoints["categories"]
    name, code = category_for(value, categories)
    return value, name, code, dominant, sub_indices, reasons


def _outlook(
    future: Sequence[HourPoint],
    breakpoints: BreakpointsConfig,
    zone: ZoneInfo,
    reference: datetime,
) -> AqiOutlook | None:
    if not future:
        return None
    value, category, code, dominant, _, _ = _score(future, breakpoints)
    window_label, explicit_horizon = horizon_labels(future, zone, reference)
    lingering_hours, lingering_note = winter_smog_indicator(future, breakpoints)
    return AqiOutlook(
        window_label=window_label,
        horizon_label=explicit_horizon or window_label,
        explicit_horizon=explicit_horizon,
        value=value,
        category=category,
        category_code=code,
        dominant_pollutant=dominant,
        lingering_hours=lingering_hours,
        lingering_note=lingering_note,
    )


def _window_and_outlook(
    hours: Sequence[HourPoint],
    breakpoints: BreakpointsConfig,
    zone: ZoneInfo,
    now: datetime | None,
    include_outlook: bool,
) -> tuple[list[HourPoint], AqiOutlook | None]:
    window = list(hours[-24:])
    outlook: AqiOutlook | None = None
    if now is not None:
        past, future = split_windows(hours, now, zone)
        window = past
        if include_outlook:
            outlook = _outlook(future, breakpoints, zone, now)
    return window, outlook


@dataclass(frozen=True)
class AqiOptions:
    """Optional reference time, timezone and outlook settings for AQI computation."""

    now: datetime | None = None
    timezone: str | None = None
    include_outlook: bool = False


def compute_cpcb_style_aqi(
    hours: Sequence[HourPoint],
    breakpoints: BreakpointsConfig,
    completeness: float = 0.0,
    options: AqiOptions | None = None,
) -> AqiResult:
    """Compute the worst sub-index; never claim this is a measured official AQI."""
    settings = options or AqiOptions()
    zone, _, _ = resolve_timezone(settings.timezone)
    window, outlook = _window_and_outlook(
        hours, breakpoints, zone, settings.now, settings.include_outlook
    )
    value, category, code, dominant, sub_indices, reasons = _score(window, breakpoints)
    end_moment = _window_end(window, settings.now, zone)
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
