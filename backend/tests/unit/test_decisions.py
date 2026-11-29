"""Commute comparator, indoor rules, impact ranges and recommendation ranking."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.domain.commute import CommuteContext, compare_commutes
from app.domain.exposure import Range
from app.domain.impact import build_ledger
from app.domain.indoor import audit_indoor, window_scheduler
from app.domain.models import HourPoint, ShiftDecision
from app.domain.recommendations import RecommendationInputs, build_recommendations
from app.services.data_store import (
    breakpoints,
    emission_factors,
    exposure_assumptions,
    indoor_rules,
)

A = exposure_assumptions()
F = emission_factors()
C = CommuteContext(A, F)
BP = breakpoints()


def test_commute_ranking_includes_tradeoffs_without_safety_claims() -> None:
    results = compare_commutes(10, ["car", "bus", "metro", "cycle"], 120, C)
    assert [item.rank for item in results] == [1, 2, 3, 4]
    assert {item.mode for item in results} == {"car", "bus", "metro", "cycle"}
    assert next(item for item in results if item.mode == "cycle").co2e_g.high == 0
    assert all("safety rating" in item.note for item in results)


def test_indoor_rules_trigger_and_rank() -> None:
    housing = {
        "ventilation": "often",
        "gaps": True,
        "cooking_fuel": "biomass",
        "cooking_exhaust": False,
        "incense_or_coils": True,
        "dry_sweeping": True,
        "heating_type": "wood",
        "purifier": False,
        "indoor_smoking": True,
    }
    fixes = audit_indoor(housing, indoor_rules())
    ids = {fix.rule_id for fix in fixes}
    assert {"IN-COOK-001", "IN-COOK-002", "IN-HEAT-001", "IN-FILT-001"} <= ids
    assert all(fixes[i].score >= fixes[i + 1].score for i in range(len(fixes) - 1))
    assert any("carbon monoxide" in fix.caveat.lower() for fix in fixes)


def test_window_scheduler_picks_cleanest_hour() -> None:
    start = datetime(2026, 11, 27, tzinfo=UTC)
    values = [200.0] * 25
    values[3] = 20.0
    hours = [
        HourPoint(timestamp=start + timedelta(hours=i), values={"pm2_5": v})
        for i, v in enumerate(values)
    ]
    window = window_scheduler(hours, BP, timezone="Asia/Kolkata")
    assert window is not None
    assert "Heuristic" in window.advice
    assert window.mean_pm25 == 20.0
    assert "08:30 IST" in window.start


def test_uncertain_benefit_when_range_crosses_zero() -> None:
    baseline = Range(low=100, high=140)
    plan = Range(low=90, high=150)
    ledger = build_ledger(
        type("R", (), {"index": baseline, "label": "baseline"})(),
        type("R", (), {"index": plan, "label": "plan"})(),
        Range(low=-20, high=80),
        False,
    )
    assert ledger.uncertain_benefit is True
    assert ledger.relative_change.low < 0 < ledger.relative_change.high
    assert any("typical" in item for item in ledger.limitations)


def test_recommendations_are_ranked_and_grounded() -> None:
    decision = ShiftDecision(
        routine_id="r1",
        member_id="m1",
        action="shift",
        usual_start="09:00",
        suggested_start="07:00",
        usual_exposure=Range(low=100, high=140),
        best_exposure=Range(low=60, high=90),
        improvement=0.4,
        reason="lower modeled exposure",
        uncertainty=0.1,
        peak_category="moderate",
    )
    fixes = audit_indoor(
        {
            "ventilation": "often",
            "gaps": True,
            "cooking_fuel": "lpg",
            "cooking_exhaust": False,
            "incense_or_coils": False,
            "dry_sweeping": False,
            "heating_type": "none",
            "purifier": True,
            "indoor_smoking": False,
        },
        indoor_rules(),
    )
    inputs = RecommendationInputs(
        [decision], fixes, [], None, "2026-11-27T00:00:00+00:00", "Green4U", 5, False
    )
    items = build_recommendations(inputs)
    assert [item.rank for item in items] == list(range(1, len(items) + 1))
    assert len({item.item_id for item in items}) == len(items)
    assert all(item.evidence.rule_id for item in items)
