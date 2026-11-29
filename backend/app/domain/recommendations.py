"""Construction and deterministic ranking of typed recommendations (R6-R9)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

from app.domain import _recommendation_parts as _parts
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


@dataclass(frozen=True)
class RecommendationInputs:
    """Deterministic plan values used to build ranked recommendations."""

    decisions: Sequence[ShiftDecision]
    fixes: Sequence[IndoorFix]
    commutes: Sequence[CommuteComparison]
    window: VentWindow | None
    fetched_at: str
    community_code: str | None
    threshold: int
    low_confidence: bool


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
    action = _parts.shift_action(decision, intro, label, activity, local_start)
    return Recommendation(
        item_id=f"shift-{decision.routine_id}",
        kind=kind,
        member_id=decision.member_id,
        action=action,
        facts=_parts.shift_facts(decision, activity, label, local_start),
        evidence=_parts.shift_evidence(decision, fetched_at, AIR_SOURCE, PROVENANCE),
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


def commute_recommendation(
    comparison: CommuteComparison, fetched_at: str, low_confidence: bool
) -> Recommendation:
    """Build a commute recommendation with ranked modes and conditional CO2e savings."""
    best = comparison.modes[0] if comparison.modes else None
    saving, note = avoided_co2e(comparison)
    action = _parts.commute_action(comparison, best, note)
    rows = _parts.mode_rows(comparison)
    return Recommendation(
        item_id=f"commute-{comparison.routine_id}",
        kind="commute",
        member_id=comparison.member_id,
        action=action,
        facts=_parts.commute_facts(comparison, best, saving, note, rows),
        evidence=_parts.commute_evidence(fetched_at, AIR_SOURCE, PROVENANCE),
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


def build_recommendations(inputs: RecommendationInputs) -> list[Recommendation]:
    """Build, rank, and return all recommendations from the supplied plan inputs."""
    items = [
        shift_recommendation(decision, inputs.fetched_at, inputs.low_confidence)
        for decision in inputs.decisions
    ]
    items += [indoor_recommendation(fix, inputs.fetched_at) for fix in inputs.fixes]
    items += [
        commute_recommendation(item, inputs.fetched_at, inputs.low_confidence)
        for item in inputs.commutes
    ]
    if inputs.window is not None:
        items.append(window_recommendation(inputs.window, inputs.fetched_at))
    if inputs.community_code:
        items.append(community_recommendation(inputs.community_code, inputs.threshold))
    return rank_recommendations(items)
