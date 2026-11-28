"""Construction and deterministic ranking of typed recommendations (R6-R9)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import cast

from app.domain.commute import avoided_co2e
from app.domain.exposure import relative_change
from app.domain.models import (
    CommuteComparison,
    Evidence,
    ImpactItem,
    IndoorFix,
    Recommendation,
    ShiftDecision,
    VentWindow,
)

AIR_SOURCE = "Open-Meteo Air Quality API, CAMS modeled forecast"
PROVENANCE = "modeled"


def shift_recommendation(
    decision: ShiftDecision, fetched_at: str, low_confidence: bool
) -> Recommendation:
    """Build a grounded shift/keep/indoor recommendation from a planner decision."""
    change = relative_change(decision.usual_exposure, decision.best_exposure)
    kind = decision.action
    local_start = decision.suggested_start_local or f"{decision.suggested_start} local"
    label = decision.member_label or f"member {decision.member_id}"
    activity = decision.activity or "this activity"
    intro = f"For {label}, {activity} at {local_start}"
    if decision.action == "shift":
        action = f"For {label}, move {activity} to {local_start}: {decision.reason}"
    elif decision.action == "keep":
        action = f"{intro}: keep the usual time. {decision.reason}"
    else:
        action = f"{intro}: choose an indoor or shorter version. {decision.reason}"
    return Recommendation(
        item_id=f"shift-{decision.routine_id}",
        kind=kind,
        member_id=decision.member_id,
        action=action,
        facts={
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
        },
        evidence=Evidence(
            rule_id=f"PLAN-SHIFT-{decision.action.upper()}",
            sources=[AIR_SOURCE, "CPCB-style AQI methodology (indicative)"],
            provenance=PROVENANCE,
            fetched_at=fetched_at,
            assumptions=[decision.forecast_caveat, f"uncertainty band {decision.uncertainty}"],
        ),
        assumptions=[decision.forecast_caveat, "whole-duration hourly means; illustrative factors"],
        confidence="low" if low_confidence else "medium",
        impact=ImpactItem(exposure_index=decision.best_exposure, relative_change=change),
    )


def indoor_recommendation(fix: IndoorFix, fetched_at: str) -> Recommendation:
    """Build an indoor-source recommendation with rule evidence and no measured AQI claim."""
    return Recommendation(
        item_id=f"indoor-{fix.rule_id}",
        kind="indoor",
        member_id=None,
        action=fix.recommendation,
        facts={"score": fix.score, "cost_tier": fix.cost_tier, "effort": fix.effort},
        evidence=Evidence(
            rule_id=fix.rule_id,
            sources=[fix.source],
            provenance="rule-based",
            fetched_at=fetched_at,
            assumptions=[fix.evidence_level, fix.caveat],
        ),
        assumptions=[fix.caveat, "no indoor AQI is claimed"],
        confidence="medium" if fix.evidence_level != "illustrative" else "low",
        impact=ImpactItem(note="Source reduction; magnitude not measured."),
    )


def _mode_rows(comparison: CommuteComparison) -> list[dict[str, float | str]]:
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


def commute_recommendation(
    comparison: CommuteComparison, fetched_at: str, low_confidence: bool
) -> Recommendation:
    """Build a commute recommendation with ranked modes and conditional CO2e savings."""
    best = comparison.modes[0] if comparison.modes else None
    saving, note = avoided_co2e(comparison)
    action = (
        f"For the {comparison.distance_km:g} km commute at {comparison.time_label}, "
        f"{best.mode} has the best modeled trade-off ({best.time_min:g} min). {note}"
        if best is not None
        else f"No comparable modes for the {comparison.distance_km:g} km commute."
    )
    return Recommendation(
        item_id=f"commute-{comparison.routine_id}",
        kind="commute",
        member_id=comparison.member_id,
        action=action,
        facts={
            "routine_id": comparison.routine_id,
            "distance_km": comparison.distance_km,
            "current_mode": comparison.current_mode,
            "best_mode": best.mode if best else None,
            "time_label": comparison.time_label,
            "pm25_mean": comparison.pm25_mean,
            "co2e_note": note,
            "co2e_avoided_low_g": saving.low,
            "co2e_avoided_high_g": saving.high,
            "modes": _mode_rows(comparison),
        },
        evidence=Evidence(
            rule_id="COMMUTE-COMPARE-001",
            sources=[AIR_SOURCE, "Indicative passenger transport emission factors"],
            provenance="modeled",
            fetched_at=fetched_at,
            assumptions=["illustrative exposure and emission factors; not a lifecycle assessment"],
        ),
        assumptions=[note, "trip-window PM2.5 mean, not a 72-hour average"],
        confidence="low" if low_confidence else "medium",
        impact=ImpactItem(exposure_index=best.exposure if best else None, co2e_g=saving, note=note),
    )


def window_recommendation(window: VentWindow, fetched_at: str) -> Recommendation:
    """Build a ventilation-window recommendation labeled as a heuristic."""
    return Recommendation(
        item_id="window-best",
        kind="window",
        member_id=None,
        action=window.advice,
        facts={"mean_pm25": window.mean_pm25, "category": window.category_code},
        evidence=Evidence(
            rule_id="IN-VENT-001",
            sources=[AIR_SOURCE, "ventilation scheduling heuristic"],
            provenance="modeled",
            fetched_at=fetched_at,
            assumptions=[window.advice],
        ),
        assumptions=["heuristic, modeled outdoor values; no indoor AQI is claimed"],
        confidence="low",
        impact=ImpactItem(note="Short ventilation at lower modeled outdoor pollution."),
    )


def community_recommendation(code: str, threshold: int) -> Recommendation:
    """Build a community pledge recommendation with its anonymity threshold."""
    return Recommendation(
        item_id="community-pledge",
        kind="community",
        member_id=None,
        action=(
            f"Join community {code} by pledging one low-emission action; "
            f"aggregates appear only at {threshold}+ contributors."
        ),
        facts={"community_code": code, "threshold": threshold},
        evidence=Evidence(
            rule_id="COMMUNITY-001",
            sources=["community pledge ledger"],
            provenance="self-reported",
            fetched_at="",
            assumptions=["pledges are self-reported and pseudonymised"],
        ),
        assumptions=["self-reported pledges; counts only, no individual references"],
        confidence="low",
        impact=ImpactItem(note="Collective signal only; no direct exposure estimate."),
    )


def priority(item: Recommendation) -> tuple[float, int]:
    """Return a deterministic ranking key that favors larger improvements."""
    improvement = abs(float(cast(float | int | str, item.facts.get("improvement", 0))))
    order = {
        "indoor": 0,
        "shift": 0,
        "keep": 0,
        "commute": 1,
        "window": 2,
        "community": 3,
        "general": 4,
    }
    return (-improvement, order.get(item.kind, 5))


def rank_recommendations(items: list[Recommendation]) -> list[Recommendation]:
    """Sort entirely in Python; the LLM never changes order or numbers."""
    items.sort(key=priority)
    for rank, item in enumerate(items, start=1):
        item.rank = rank
    return items


def build_recommendations(
    decisions: Sequence[ShiftDecision],
    fixes: Sequence[IndoorFix],
    commutes: Sequence[CommuteComparison],
    window: VentWindow | None,
    fetched_at: str,
    community_code: str | None,
    threshold: int,
    low_confidence: bool,
) -> list[Recommendation]:
    """Build, rank, and return all recommendations from the supplied plan inputs."""
    items = [shift_recommendation(decision, fetched_at, low_confidence) for decision in decisions]
    items += [indoor_recommendation(fix, fetched_at) for fix in fixes]
    items += [commute_recommendation(item, fetched_at, low_confidence) for item in commutes]
    if window is not None:
        items.append(window_recommendation(window, fetched_at))
    if community_code:
        items.append(community_recommendation(community_code, threshold))
    return rank_recommendations(items)
