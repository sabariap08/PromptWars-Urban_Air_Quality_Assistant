"""Private payload helpers for commute recommendations."""

from __future__ import annotations

from app.domain.models import CommuteComparison, Evidence, ModeResult, Range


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


def _commute_core_facts(
    comparison: CommuteComparison, best: ModeResult | None, note: str
) -> dict[str, object]:
    """Build scalar commute facts shared by recommendation payloads.

    Args:
        comparison: Compared commute modes for one routine.
        best: Best modeled mode, or None when no modes are comparable.
        note: Additional CO2e explanation.

    Returns:
        Scalar JSON-safe commute facts.

    """
    return {
        "routine_id": comparison.routine_id,
        "distance_km": comparison.distance_km,
        "current_mode": comparison.current_mode,
        "best_mode": best.mode if best else None,
        "time_label": comparison.time_label,
        "pm25_mean": comparison.pm25_mean,
        "co2e_note": note,
    }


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
        **_commute_core_facts(comparison, best, note),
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
