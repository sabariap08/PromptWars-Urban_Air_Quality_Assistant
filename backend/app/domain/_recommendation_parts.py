"""Private payload helpers for recommendation construction."""

from __future__ import annotations

from app.domain.models import CommuteComparison, Evidence, ModeResult, Range, ShiftDecision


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


def commute_action(comparison: CommuteComparison, best: ModeResult | None, note: str) -> str:
    """Return user-facing wording for a commute comparison.

    Args:
        comparison: Compared commute modes for one routine.
        best: Best modeled mode, or None when no modes are comparable.
        note: Additional CO2e explanation.

    Returns:
        A concise recommendation sentence, including a no-data fallback.

    """
    return (
        f"For the {comparison.distance_km:g} km commute at {comparison.time_label}, "
        f"{best.mode} has the best modeled trade-off ({best.time_min:g} min). {note}"
        if best is not None
        else f"No comparable modes for the {comparison.distance_km:g} km commute."
    )


def commute_facts(
    comparison: CommuteComparison,
    best: ModeResult | None,
    saving: Range,
    note: str,
    rows: list[dict[str, float | str]],
) -> dict[str, object]:
    """Build explainable facts for a commute recommendation.

    Args:
        comparison: Compared commute modes for one routine.
        best: Best modeled mode, or None when no modes are comparable.
        saving: Avoided CO2e range for the best mode.
        note: Additional CO2e explanation.
        rows: JSON-safe per-mode table rows.

    Returns:
        A JSON-safe dictionary containing commute and emissions facts.

    """
    return {
        "routine_id": comparison.routine_id,
        "distance_km": comparison.distance_km,
        "current_mode": comparison.current_mode,
        "best_mode": best.mode if best else None,
        "time_label": comparison.time_label,
        "pm25_mean": comparison.pm25_mean,
        "co2e_note": note,
        "co2e_avoided_low_g": saving.low,
        "co2e_avoided_high_g": saving.high,
        "modes": rows,
    }


def commute_evidence(fetched_at: str, source: str, provenance: str) -> Evidence:
    """Build evidence metadata for a commute recommendation.

    Args:
        fetched_at: Forecast fetch timestamp.
        source: Forecast provider name.
        provenance: Forecast provenance explanation.

    Returns:
        Evidence with rule id, sources, assumptions and provenance.

    """
    return Evidence(
        rule_id="COMMUTE-COMPARE-001",
        sources=[source, "Indicative passenger transport emission factors"],
        provenance=provenance,
        fetched_at=fetched_at,
        assumptions=["illustrative exposure and emission factors; not a lifecycle assessment"],
    )
