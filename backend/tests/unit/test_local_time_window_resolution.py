"""Time-window behavior for live-shaped hourly payloads and local HH:MM candidates."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from app.domain.aqi import AqiOptions, compute_cpcb_style_aqi
from app.domain.models import HourPoint, Range, ShiftDecision
from app.domain.planner import PlanContext, plan_routine
from app.domain.recommendations import shift_recommendation
from app.domain.validation import validate_forecast
from app.services.data_store import breakpoints, exposure_assumptions

BP = breakpoints()
A = exposure_assumptions()


def local_payload(start_local: datetime, hours: int, pm: float) -> dict[str, Any]:
    times = [
        (start_local + timedelta(hours=index)).strftime("%Y-%m-%dT%H:%M") for index in range(hours)
    ]
    values = {
        "pm2_5": [pm] * hours,
        "pm10": [30.0] * hours,
        "nitrogen_dioxide": [20.0] * hours,
        "sulphur_dioxide": [20.0] * hours,
        "ozone": [10.0] * hours,
        "carbon_monoxide": [500.0] * hours,
    }
    weather = {
        "temperature_2m": [10.0] * hours,
        "relative_humidity_2m": [70.0] * hours,
        "wind_speed_10m": [4.0] * hours,
        "boundary_layer_height": [300.0] * hours,
    }
    return {
        "air": {"hourly": {"time": times, **values}},
        "weather": {"hourly": {"time": times, **weather}},
    }


def test_live_shaped_payload_aqi_ends_at_current_hour() -> None:
    start = datetime(2026, 11, 26, tzinfo=ZoneInfo("Asia/Kolkata"))
    payload = local_payload(start, 72, 20.0)
    for index in range(38, 72):
        payload["air"]["hourly"]["pm2_5"][index] = 900.0
    report = validate_forecast(payload["air"], payload["weather"], "Asia/Kolkata")
    now = datetime(2026, 11, 27, 14, tzinfo=ZoneInfo("Asia/Kolkata"))
    options = AqiOptions(now=now, timezone="Asia/Kolkata", include_outlook=True)
    result = compute_cpcb_style_aqi(report.hours, BP, report.completeness, options)
    assert result.window_label == "last 24 h to 14:00 IST"
    assert result.window_end is not None and "14:00 IST" in result.window_end
    assert result.value is not None and result.value < 100
    assert result.outlook is not None
    assert "forecast" in result.outlook.label.lower()
    assert "next 24 h" in result.outlook.window_label


def test_eighteen_oclock_candidate_is_today_not_yesterday() -> None:
    from app.domain.time_windows import (
        format_clock,
        next_occurrence,
        resolve_timezone,
        split_windows,
    )

    zone, defaulted, warning = resolve_timezone("Asia/Kolkata")
    assert defaulted is False and warning is None
    now = datetime(2026, 11, 27, 14, tzinfo=zone)
    start = next_occurrence("18:00", now, zone)
    assert start.date() == date(2026, 11, 27)
    assert format_clock(start, zone) == "18:00 IST"
    past, future = split_windows(
        [HourPoint(timestamp=start + timedelta(hours=i), values={}) for i in range(-10, 12)],
        now,
        zone,
    )
    assert all(point.timestamp.date() <= now.date() for point in past)
    assert all(point.timestamp > now.replace(minute=0, second=0, microsecond=0) for point in future)


def test_planner_uses_future_hours_for_local_candidate() -> None:
    zone = ZoneInfo("Asia/Kolkata")
    now = datetime(2026, 11, 27, 14, tzinfo=zone)
    start_local = datetime(2026, 11, 26, tzinfo=zone)
    values = [500.0] * 72
    values[42] = 20.0
    hours = [
        HourPoint(
            timestamp=(start_local + timedelta(hours=i)).astimezone(UTC),
            values={"pm2_5": value, "pm10": 30.0},
        )
        for i, value in enumerate(values)
    ]
    routine = {
        "id": "r1",
        "member_id": "m1",
        "activity": "outdoor_play",
        "duration_min": 60,
        "usual_start": "15:00",
        "window_start": "15:00",
        "window_end": "19:30",
        "mode": "walk",
    }
    context = PlanContext(BP, A, 1.0, 0.15, now=now, timezone=zone)
    decision = plan_routine(routine, {"id": "m1", "age_band": "adult"}, hours, context)
    assert decision.suggested_start == "18:00"
    assert "18:00 IST" in decision.suggested_start_local


def test_recommendation_text_shows_local_time() -> None:
    decision = ShiftDecision(
        routine_id="r1",
        member_id="m1",
        action="shift",
        usual_start="09:00",
        suggested_start="18:00",
        suggested_start_local="2026-11-27 18:00 IST",
        usual_exposure=Range(low=100, high=140),
        best_exposure=Range(low=60, high=90),
        improvement=0.4,
        reason="lower modeled exposure",
        uncertainty=0.1,
        peak_category="moderate",
    )
    item = shift_recommendation(decision, "2026-11-27T14:00:00+05:30", False)
    assert "18:00 IST" in item.action
    assert "UTC" not in item.action


def test_post_midnight_window_crosses_local_midnight() -> None:
    from app.domain.time_windows import next_occurrence, split_windows

    zone = ZoneInfo("Asia/Kolkata")
    now = datetime(2026, 11, 27, 23, 30, tzinfo=zone)
    assert next_occurrence("00:30", now, zone).date() == date(2026, 11, 28)
    hours = [
        HourPoint(
            timestamp=(datetime(2026, 11, 27, tzinfo=zone) + timedelta(hours=i)).astimezone(UTC),
            values={},
        )
        for i in range(48)
    ]
    past, future = split_windows(hours, now, zone)
    assert past[-1].timestamp.astimezone(zone).hour == 23
    assert future[0].timestamp.astimezone(zone).hour == 0


@pytest.mark.parametrize(
    ("zone_name", "abbreviation"),
    [("Asia/Kolkata", "IST"), ("America/New_York", "EDT")],
)
def test_dst_free_and_dst_zones_format_local(zone_name: str, abbreviation: str) -> None:
    from app.domain.time_windows import format_clock, next_occurrence, resolve_timezone

    zone, _, _ = resolve_timezone(zone_name)
    local_now = datetime(2026, 6, 15, 14, tzinfo=zone)
    assert format_clock(local_now, zone).endswith(abbreviation)
    assert next_occurrence("18:00", local_now, zone).hour == 18


def test_dst_spring_forward_skips_nonexistent_local_time() -> None:
    from app.domain.time_windows import format_clock, next_occurrence

    zone = ZoneInfo("America/New_York")
    now = datetime(2026, 3, 8, 1, 30, tzinfo=zone)
    start = next_occurrence("02:30", now, zone)
    assert format_clock(start, zone).endswith("EDT")
    assert start.astimezone(UTC).strftime("%H:%M") == "07:30"
