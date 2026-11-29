"""Commute grounding: per-routine modes, trip PM and honest CO2e."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.domain.commute import (
    CommuteContext,
    avoided_co2e,
    commute_modes,
    compare_commutes,
    trip_pm_mean,
)
from app.domain.models import CommuteComparison, HourPoint
from app.services.data_store import emission_factors, exposure_assumptions

A = exposure_assumptions()
F = emission_factors()
C = CommuteContext(A, F)


def make_comparison(current_mode: str) -> CommuteComparison:
    modes = commute_modes(current_mode, F)
    return CommuteComparison(
        routine_id="r1",
        member_id="m1",
        distance_km=8.0,
        current_mode=current_mode,
        modes=compare_commutes(8.0, modes, 100.0, C),
        pm25_mean=100.0,
        time_label="2026-11-27 09:00 IST",
    )


def test_commute_modes_keep_baseline_and_exclude_indoor() -> None:
    modes = commute_modes("car", F)
    assert "car" in modes
    assert "indoor" not in modes
    assert set(modes) == set(F["modes"])


def test_compare_commutes_uses_realistic_default_occupancy() -> None:
    results = compare_commutes(10.0, ["car", "metro"], 100.0, C)
    car = next(item for item in results if item.mode == "car")
    metro = next(item for item in results if item.mode == "metro")
    assert car.co2e_g.high == 1100
    assert metro.co2e_g.high <= 15
    assert [item.rank for item in results] == [1, 2]


def test_trip_mean_uses_future_window_not_whole_payload() -> None:
    zone = ZoneInfo("Asia/Kolkata")
    now = datetime(2026, 11, 27, 8, tzinfo=zone)
    values = [500.0] * 72
    values[33] = 20.0
    hours: list[HourPoint] = []
    for index, value in enumerate(values):
        local = datetime(2026, 11, 26, tzinfo=zone) + timedelta(hours=index)
        hours.append(HourPoint(timestamp=local.astimezone(UTC), values={"pm2_5": value}))
    routine: dict[str, Any] = {
        "usual_start": "09:00",
        "duration_min": 60,
        "mode": "car",
        "activity": "work_commute",
    }
    assert trip_pm_mean(hours, routine, now, zone) == 20.0


def test_avoided_co2e_compares_only_actual_current_mode() -> None:
    car_saving, _car_note = avoided_co2e(make_comparison("car"))
    metro_saving, metro_note = avoided_co2e(make_comparison("metro"))
    assert car_saving.high > car_saving.low > 0
    assert metro_saving.low == 0 and metro_saving.high == 0
    assert "no" in metro_note.lower() and "co2e" in metro_note.lower()
    assert "car" not in metro_note.lower()
