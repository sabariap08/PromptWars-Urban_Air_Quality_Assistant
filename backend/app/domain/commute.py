"""Commute trade-off comparison. Results show ranges, never safety labels."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from app.domain._time_fields import zone_for
from app.domain.config_records import EmissionFactorsConfig, EmissionModeConfig, ExposureConfig
from app.domain.exposure import ExposureContext, exposure_range
from app.domain.models import CommuteComparison, HourPoint, ModeResult, Range
from app.domain.numeric import round_significant, weighted_window_mean
from app.domain.records import RoutineRecord
from app.domain.time_windows import as_utc, hour_offset, next_occurrence

MODE_TO_ENVIRONMENT = {
    "walk": "walk",
    "cycle": "cycle",
    "two_wheeler": "two_wheeler",
    "car": "car_recirculate",
    "auto_rickshaw": "auto_rickshaw",
    "bus": "bus",
    "metro": "metro",
}


@dataclass(frozen=True)
class CommuteContext:
    """Shared exposure and emission assumptions for one commute comparison."""

    assumptions: ExposureConfig
    factors: EmissionFactorsConfig
    occupancy: int | None = None


@dataclass(frozen=True)
class ModeContext:
    """Resolved mode configuration for one commute option."""

    config: EmissionModeConfig
    assumptions: ExposureConfig
    factors: EmissionFactorsConfig
    occupancy: int | None


def co2e_range(
    distance_km: float, mode: str, factors: EmissionFactorsConfig, occupancy: int
) -> Range:
    """Return a low/high CO2e range for a trip, divided by plausible occupancy."""
    config = factors["modes"][mode]
    divisor = max(1, occupancy or config.get("default_occupancy", 1))
    low = distance_km * config["low"] / divisor
    high = distance_km * config["high"] / divisor
    return Range(low=round_significant(low), high=round_significant(high))


def commute_modes(current_mode: str, factors: EmissionFactorsConfig) -> list[str]:
    """Return the current mode first, then the other known commute modes."""
    options = [mode for mode in factors["modes"] if mode != "indoor"]
    baseline = [current_mode] if current_mode in options else []
    return baseline + [mode for mode in options if mode != current_mode]


def trip_pm_mean(
    hours: Sequence[HourPoint],
    routine: RoutineRecord,
    now: datetime,
    timezone: str | ZoneInfo | None = None,
) -> float:
    """Return the mean PM2.5 during a routine's next occurrence in the forecast."""
    zone = zone_for(timezone)
    start = next_occurrence(routine["usual_start"], as_utc(now), zone)
    offset = hour_offset(hours, start, zone)
    values = [point.values.get("pm2_5") for point in hours]
    duration_h = routine["duration_min"] / 60
    return weighted_window_mean(values, offset, duration_h)


def _mode_result(distance_km: float, mode: str, pm_mean: float, context: ModeContext) -> ModeResult:
    speed = context.config["speed_kmh"]
    duration_h = distance_km / speed if speed > 0 else 0.0
    exposure = exposure_range(
        pm_mean,
        duration_h,
        "commute",
        MODE_TO_ENVIRONMENT.get(mode, "outdoor"),
        ExposureContext(context.assumptions),
    ).index
    default_occupancy = context.config.get("default_occupancy", 1)
    chosen_occupancy = (
        context.occupancy if context.occupancy and context.occupancy > 0 else default_occupancy
    )
    return ModeResult(
        mode=mode,
        time_min=round_significant(duration_h * 60),
        exposure=exposure,
        co2e_g=co2e_range(distance_km, mode, context.factors, chosen_occupancy),
        rank=0,
    )


def _score_results(results: list[ModeResult]) -> None:
    max_exposure = max((item.exposure.high for item in results), default=1.0) or 1.0
    max_co2e = max((item.co2e_g.high for item in results), default=1.0) or 1.0
    scores: dict[str, float] = {}
    for item in results:
        score = 0.6 * item.exposure.high / max_exposure + 0.4 * item.co2e_g.high / max_co2e
        scores[item.mode] = score
        item.note = f"Trade-off score {score:.2f}; indicative, not a safety rating."
    results.sort(key=lambda item: scores[item.mode])
    for rank, item in enumerate(results, start=1):
        item.rank = rank


def compare_commutes(
    distance_km: float, modes: list[str], pm_mean: float, context: CommuteContext
) -> list[ModeResult]:
    """Rank by a documented trade-off score, not by an unsupported 'safest' claim."""
    results: list[ModeResult] = []
    factors_by_mode = context.factors["modes"]
    for mode in modes:
        if mode not in factors_by_mode:
            continue
        mode_context = ModeContext(
            factors_by_mode[mode], context.assumptions, context.factors, context.occupancy
        )
        results.append(_mode_result(distance_km, mode, pm_mean, mode_context))
    _score_results(results)
    return results


def avoided_co2e(comparison: CommuteComparison) -> tuple[Range, str]:
    """Return an avoided-CO2e range and note, or zero when no saving is supportable."""
    current = next(
        (item for item in comparison.modes if item.mode == comparison.current_mode), None
    )
    if current is None or not comparison.modes:
        return Range(low=0, high=0), "No current mode baseline; no CO2e saving claimed."
    best = comparison.modes[0]
    if best.mode == current.mode or best.co2e_g.high >= current.co2e_g.low:
        note = (
            f"No CO2e saving claimed; {current.mode} is already among the "
            "lowest-emission plausible options."
        )
        return Range(low=0, high=0), note
    saving = Range(
        low=round_significant(max(0.0, current.co2e_g.low - best.co2e_g.high)),
        high=round_significant(max(0.0, current.co2e_g.high - best.co2e_g.low)),
    )
    note = f"Avoided CO2e vs current {current.mode} only if {best.mode} is chosen."
    return saving, note
