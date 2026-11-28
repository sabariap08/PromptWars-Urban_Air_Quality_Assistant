"""Illustrative relative exposure index. No absorbed dose or health effect is inferred."""

from __future__ import annotations

from typing import cast

from app.domain.models import ExposureResult, Range
from app.domain.numeric import round_significant

__all__ = ["ExposureResult", "Range", "exposure_range", "relative_change"]

BASELINE_PM25 = 25.0
BASELINE_HOURS = 8.0
BASELINE_INDEX = 100.0
BASELINE_RAW = BASELINE_PM25 * BASELINE_HOURS


def exposure_range(
    pm_mean: float,
    duration_hours: float,
    activity: str,
    mode: str,
    assumptions: dict[str, object],
    sensitivity: str = "adult",
) -> ExposureResult:
    """Return low/high relative index using the supplied assumption tables."""
    breathing_factors = cast(dict[str, dict[str, object]], assumptions["breathing_factor"])
    breathing = breathing_factors.get(activity, breathing_factors["light"])
    environments = cast(dict[str, dict[str, object]], assumptions["microenvironment_factor"])
    environment = environments.get(mode, environments["outdoor"])
    sensitivity_values = cast(dict[str, float], assumptions["sensitivity_multiplier"])
    multiplier = float(sensitivity_values.get(sensitivity, 1.0))
    low = (
        pm_mean
        * duration_hours
        * cast(float, breathing["low"])
        * cast(float, environment["low"])
        * multiplier
    )
    high = (
        pm_mean
        * duration_hours
        * cast(float, breathing["high"])
        * cast(float, environment["high"])
        * multiplier
    )
    scale = BASELINE_RAW / BASELINE_INDEX
    return ExposureResult(
        index=Range(
            low=round_significant(low / scale),
            high=round_significant(high / scale),
        ),
        raw=Range(low=round_significant(low), high=round_significant(high)),
        factors={
            "breathing_low": cast(float, breathing["low"]),
            "breathing_high": cast(float, breathing["high"]),
            "mode_low": cast(float, environment["low"]),
            "mode_high": cast(float, environment["high"]),
        },
        sensitivity=multiplier,
    )


def relative_change(baseline: Range, plan: Range) -> Range:
    """Fractional change of the plan against baseline, as a low/high range."""
    low = (plan.low - baseline.high) / baseline.high if baseline.high else 0.0
    high = (plan.high - baseline.low) / baseline.low if baseline.low else 0.0
    return Range(
        low=round_significant(min(low, high)),
        high=round_significant(max(low, high)),
    )
