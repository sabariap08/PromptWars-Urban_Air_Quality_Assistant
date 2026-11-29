"""Grounded plan wording, distinct keep kind and unique ranked ids."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from pydantic import ValidationError

from app.domain.exposure import Range
from app.domain.models import HourPoint, ShiftDecision
from app.domain.planner import PlanContext, plan_routine
from app.domain.recommendations import (
    RecommendationInputs,
    build_recommendations,
    shift_recommendation,
)
from app.services.data_store import breakpoints, exposure_assumptions, indoor_rules

BP = breakpoints()
A = exposure_assumptions()
NOW = datetime(2026, 11, 27, tzinfo=UTC)
ROUTINE = {
    "id": "r1",
    "member_id": "m1",
    "activity": "outdoor_play",
    "duration_min": 60,
    "usual_start": "09:00",
    "window_start": "07:00",
    "window_end": "15:00",
    "mode": "outdoor",
}
MEMBER = {"id": "m1", "age_band": "adult"}


def make_hours(values: list[float]) -> list[HourPoint]:
    return [
        HourPoint(
            timestamp=NOW + timedelta(hours=index),
            values={"pm2_5": value, "pm10": value},
        )
        for index, value in enumerate(values)
    ]


def decision(action: str, routine_id: str = "r1") -> ShiftDecision:
    return ShiftDecision(
        routine_id=routine_id,
        member_id="m1",
        action=action,  # type: ignore[arg-type]
        activity="outdoor_play",
        member_label="member m1 (adult)",
        usual_start="09:00",
        suggested_start="07:00",
        suggested_start_local="2026-11-27 07:30 IST",
        usual_exposure=Range(low=100, high=140),
        best_exposure=Range(low=60, high=90),
        improvement=0.4,
        reason="lower modeled exposure",
        uncertainty=0.1,
        peak_category="moderate",
    )


def test_planner_populates_activity_and_member_label() -> None:
    context = PlanContext(BP, A, 1.0, 0.15, now=NOW)
    result = plan_routine(ROUTINE, MEMBER, make_hours([100.0] * 24), context)
    assert result.activity == "outdoor_play"
    assert "m1" in result.member_label
    assert "adult" in result.member_label.lower()


@pytest.mark.parametrize(
    ("action", "kind", "verb"),
    [("shift", "shift", "move"), ("keep", "keep", "keep"), ("indoor", "indoor", "indoor")],
)
def test_action_names_member_activity_local_time_and_reason(
    action: str, kind: str, verb: str
) -> None:
    item = shift_recommendation(decision(action), "2026-11-27T00:00:00+00:00", False)
    text = item.action.lower()
    assert item.kind == kind
    assert "member m1 (adult)" in text
    assert "outdoor_play" in text
    assert "2026-11-27 07:30 ist" in text
    assert "lower modeled exposure" in text
    assert verb in text
    assert item.facts["activity"] == "outdoor_play"
    assert item.facts["member_label"] == "member m1 (adult)"
    assert item.facts["reason"] == "lower modeled exposure"


def test_keep_does_not_instruct_a_move() -> None:
    item = shift_recommendation(decision("keep"), "2026-11-27T00:00:00+00:00", False)
    assert "move" not in item.action.lower()


def test_plan_recommendations_have_unique_ids_and_contiguous_ranks() -> None:
    inputs = RecommendationInputs(
        [decision("shift", "r1"), decision("keep", "r2"), decision("indoor", "r3")],
        [],
        [],
        None,
        "2026-11-27T00:00:00+00:00",
        "Green4U",
        5,
        False,
    )
    items = build_recommendations(inputs)
    assert len({item.item_id for item in items}) == len(items)
    assert [item.rank for item in items] == list(range(1, len(items) + 1))
    assert {"shift", "keep", "indoor"} <= {item.kind for item in items}


def test_indoor_rule_data_has_no_article_typo() -> None:
    recommendations: list[str] = [rule["recommendation"] for rule in indoor_rules()["rules"]]
    assert not any("a appropriately" in text for text in recommendations)
    assert any("an appropriately sized" in text for text in recommendations)


def test_unknown_extra_shift_decision_field_is_still_rejected() -> None:
    payload: dict[str, Any] = decision("shift").model_dump()
    payload["surprise"] = "nope"
    with pytest.raises(ValidationError):
        ShiftDecision.model_validate(payload)
