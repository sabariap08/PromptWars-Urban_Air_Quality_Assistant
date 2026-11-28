"""Private payload helpers for recommendation construction."""

from __future__ import annotations

from app.domain._recommendation_commute import (
    commute_action,
    commute_evidence,
    commute_facts,
)
from app.domain.models import CommuteComparison, Evidence, ShiftDecision

__all__ = [
    "commute_action",
    "commute_evidence",
    "commute_facts",
    "mode_rows",
    "shift_action",
    "shift_evidence",
    "shift_facts",
]


def shift_action(
    decision: ShiftDecision,
    intro: str,
    label: str,
    activity: str,
    local_start: str,
) -> str:
    """Return user-facing wording for a routine shift, keep, or indoor action.

    Args:
        decision: Selected timing decision with reason and action code.
        intro: Generic prefix used when the routine is not shifted.
        label: Member or household label used for shifted wording.
        activity: Routine activity name.
        local_start: Human-readable suggested local start time.

    Returns:
        A concise recommendation sentence.

    """
    if decision.action == "shift":
        return f"For {label}, move {activity} to {local_start}: {decision.reason}"
    if decision.action == "keep":
        return f"{intro}: keep the usual time. {decision.reason}"
    return f"{intro}: choose an indoor or shorter version. {decision.reason}"


def shift_facts(
    decision: ShiftDecision, activity: str, label: str, local_start: str
) -> dict[str, object]:
    """Build explainable facts for a timing recommendation.

    Args:
        decision: Selected timing decision.
        activity: Routine activity name.
        label: Member or household label.
        local_start: Human-readable suggested local start time.

    Returns:
        A JSON-safe dictionary containing exposure, timing and uncertainty facts.

    """
    return {
        "activity": activity,
        "member_label": label,
        "reason": decision.reason,
        "usual_start": decision.usual_start,
        "suggested_start": decision.suggested_start,
        "suggested_start_local": local_start,
        "usual_exposure_low": decision.usual_exposure.low,
        "usual_exposure_high": decision.usual_exposure.high,
        "plan_exposure_low": decision.best_exposure.low,
        "plan_exposure_high": decision.best_exposure.high,
        "improvement": decision.improvement,
        "peak_category": decision.peak_category,
    }


def shift_evidence(
    decision: ShiftDecision, fetched_at: str, source: str, provenance: str
) -> Evidence:
    """Build evidence metadata for a timing recommendation.

    Args:
        decision: Selected timing decision containing forecast assumptions.
        fetched_at: Forecast fetch timestamp.
        source: Forecast provider name.
        provenance: Forecast provenance explanation.

    Returns:
        Evidence with rule id, sources, assumptions and provenance.

    """
    return Evidence(
        rule_id=f"PLAN-SHIFT-{decision.action.upper()}",
        sources=[source, "CPCB-style AQI methodology (indicative)"],
        provenance=provenance,
        fetched_at=fetched_at,
        assumptions=[decision.forecast_caveat, f"uncertainty band {decision.uncertainty}"],
    )


def mode_rows(comparison: CommuteComparison) -> list[dict[str, float | str]]:
    """Convert commute mode results into JSON-safe table rows.

    Args:
        comparison: Compared commute modes for one routine.

    Returns:
        Rows containing mode, rank, time, exposure and emissions values.

    """
    return [
        {
            "mode": item.mode,
            "rank": item.rank,
            "time_min": item.time_min,
            "exposure_low": item.exposure.low,
            "exposure_high": item.exposure.high,
            "co2e_low_g": item.co2e_g.low,
            "co2e_high_g": item.co2e_g.high,
        }
        for item in comparison.modes
    ]
