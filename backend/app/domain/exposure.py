"""Illustrative relative exposure index. No absorbed dose or health effect is inferred."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.config_records import ExposureConfig, FactorConfig
from app.domain.models import ExposureResult, Range
from app.domain.numeric import round_significant

__all__ = ["ExposureContext", "ExposureResult", "Range", "exposure_range", "relative_change"]

BASELINE_PM25 = 25.0
BASELINE_HOURS = 8.0
BASELINE_INDEX = 100.0
BASELINE_RAW = BASELINE_PM25 * BASELINE_HOURS


def _lookup_factors(
    activity: str, mode: str, assumptions: ExposureConfig, sensitivity: str
) -> tuple[FactorConfig, FactorConfig, float]:
    breathing = assumptions["breathing_factor"].get(
        activity, assumptions["breathing_factor"]["light"]
    )
    environment = assumptions["microenvironment_factor"].get(
        mode, assumptions["microenvironment_factor"]["outdoor"]
    )
    multiplier = assumptions["sensitivity_multiplier"].get(sensitivity, 1.0)
    return breathing, environment, multiplier


def _raw_exposure(
    pm_mean: float,
    duration_hours: float,
    breathing: FactorConfig,
    environment: FactorConfig,
    multiplier: float,
) -> tuple[float, float]:
    low = pm_mean * duration_hours * breathing["low"] * environment["low"] * multiplier
    high = pm_mean * duration_hours * breathing["high"] * environment["high"] * multiplier
    return low, high


@dataclass(frozen=True)
class ExposureContext:
    """Assumption tables and sensitivity used for exposure arithmetic."""

    assumptions: ExposureConfig
    sensitivity: str = "adult"


def exposure_range(
    pm_mean: float,
    duration_hours: float,
    activity: str,
    mode: str,
    context: ExposureContext,
) -> ExposureResult:
    """Return low/high relative index using the supplied assumption tables."""
    breathing, environment, multiplier = _lookup_factors(
        activity, mode, context.assumptions, context.sensitivity
    )
    low, high = _raw_exposure(pm_mean, duration_hours, breathing, environment, multiplier)
    scale = BASELINE_RAW / BASELINE_INDEX
    return ExposureResult(
        index=Range(
            low=round_significant(low / scale),
            high=round_significant(high / scale),
        ),
        raw=Range(low=round_significant(low), high=round_significant(high)),
        factors={
            "breathing_low": breathing["low"],
            "breathing_high": breathing["high"],
            "mode_low": environment["low"],
            "mode_high": environment["high"],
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
