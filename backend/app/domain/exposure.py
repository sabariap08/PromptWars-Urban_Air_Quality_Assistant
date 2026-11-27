"""Illustrative relative exposure index. No absorbed dose or health effect is inferred."""

from __future__ import annotations

from typing import Any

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
    assumptions: dict[str, Any],
    sensitivity: str = "adult",
) -> ExposureResult:
    """Return low/high relative index using the supplied assumption tables."""
    breathing = assumptions["breathing_factor"].get(
        activity, assumptions["breathing_factor"]["light"]
    )
    environment = assumptions["microenvironment_factor"].get(
        mode, assumptions["microenvironment_factor"]["outdoor"]
    )
    multiplier = float(assumptions["sensitivity_multiplier"].get(sensitivity, 1.0))
    low = pm_mean * duration_hours * breathing["low"] * environment["low"] * multiplier
    high = pm_mean * duration_hours * breathing["high"] * environment["high"] * multiplier
    scale = BASELINE_RAW / BASELINE_INDEX
    return ExposureResult(
        index=Range(
            low=round_significant(low / scale),
            high=round_significant(high / scale),
        ),
        raw=Range(low=round_significant(low), high=round_significant(high)),
        factors={
            "breathing_low": float(breathing["low"]),
            "breathing_high": float(breathing["high"]),
            "mode_low": float(environment["low"]),
            "mode_high": float(environment["high"]),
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
