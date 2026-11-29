"""Routine shifter guard rails: threshold, category cap, sensitivity and uncertainty."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.domain.models import HourPoint
from app.domain.planner import PlanContext, candidate_starts, plan_routine
from app.services.data_store import breakpoints, exposure_assumptions

BP = breakpoints()
A = exposure_assumptions()
CONTEXT = PlanContext(BP, A, 1.0, 0.15)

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
ADULT = {"id": "m1", "age_band": "adult"}


def make_hours(values: list[float]) -> list[HourPoint]:
    start = datetime(2026, 11, 27, tzinfo=UTC)
    return [
        HourPoint(timestamp=start + timedelta(hours=i), values={"pm2_5": value, "pm10": value})
        for i, value in enumerate(values)
    ]


def test_candidate_starts_are_30_minute_steps() -> None:
    starts = candidate_starts("07:00", "09:30", 60)
    assert starts[0] == "07:00"
    assert "07:30" in starts
    assert starts[-1] == "08:30"


def test_shift_when_benefit_exceeds_threshold() -> None:
    values = [40.0] * 48
    values[9] = 220.0
    hours = make_hours(values)
    decision = plan_routine(ROUTINE, ADULT, hours, CONTEXT)
    assert decision.action == "shift"
    assert decision.suggested_start != decision.usual_start
    assert decision.improvement > 0.15
    assert "Forecasts are modeled" in decision.forecast_caveat


def test_keep_schedule_when_no_material_benefit() -> None:
    decision = plan_routine(ROUTINE, ADULT, make_hours([100.0] * 24), CONTEXT)
    assert decision.action == "keep"
    assert decision.suggested_start == "09:00"
    assert "uncertainty" in decision.reason


def test_sensitive_member_gets_indoor_alternative_in_poor_air() -> None:
    child = {"id": "m1", "age_band": "child", "sensitive": True}
    decision = plan_routine(ROUTINE, child, make_hours([100.0] * 24), CONTEXT)
    assert decision.action == "indoor"
    assert decision.peak_category == "poor"


def test_severe_air_forces_indoor_for_everyone() -> None:
    decision = plan_routine(ROUTINE, ADULT, make_hours([400.0] * 24), CONTEXT)
    assert decision.action == "indoor"
    assert decision.peak_category in {"very_poor", "severe"}


def test_low_completeness_increases_uncertainty() -> None:
    hours = make_hours([100.0] * 48)
    high = plan_routine(ROUTINE, ADULT, hours, PlanContext(BP, A, 0.4, 0.15))
    low = plan_routine(ROUTINE, ADULT, hours, CONTEXT)
    assert high.uncertainty > low.uncertainty
