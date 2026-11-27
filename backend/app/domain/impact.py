"""Impact ledger with honest ranges, assumptions and limitations."""

from __future__ import annotations

from app.domain.exposure import ExposureResult, Range, relative_change
from app.domain.models import ImpactLedger
from app.domain.numeric import round_significant

DAYS_PER_WEEK = 7


def build_ledger(
    baseline: ExposureResult,
    plan: ExposureResult,
    co2e_avoided: Range,
    low_confidence: bool,
) -> ImpactLedger:
    """Compare a baseline day with the plan without claiming guaranteed benefits."""
    change = relative_change(baseline.index, plan.index)
    saving_low = baseline.index.low - plan.index.high
    saving_high = baseline.index.high - plan.index.low
    limitations = [
        "Illustrative model, not measurement; no absorbed dose or health effect is claimed.",
        "Weekly figures assume this day were typical.",
        "Forecasts are modeled and can be wrong; check a local bulletin for important decisions.",
    ]
    if low_confidence:
        limitations.insert(0, "Low forecast completeness: treat all values as low confidence.")
    return ImpactLedger(
        baseline_exposure=baseline.index,
        plan_exposure=plan.index,
        relative_change=change,
        co2e_avoided_g=co2e_avoided,
        weekly_exposure_saving=Range(
            low=round_significant(saving_low * DAYS_PER_WEEK),
            high=round_significant(saving_high * DAYS_PER_WEEK),
        ),
        uncertain_benefit=change.low <= 0 <= change.high,
        assumptions=[baseline.label, plan.label],
        limitations=limitations,
    )
