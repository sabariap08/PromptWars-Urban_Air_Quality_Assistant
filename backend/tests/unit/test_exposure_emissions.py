"""Exposure and CO2e arithmetic, including sensitivity and occupancy."""

from __future__ import annotations

from app.domain.commute import co2e_range
from app.domain.exposure import ExposureContext, exposure_range, relative_change
from app.domain.models import Range
from app.services.data_store import emission_factors, exposure_assumptions

A = exposure_assumptions()


def test_exposure_range_uses_activity_and_mode_factors() -> None:
    result = exposure_range(100, 1, "light", "walk", ExposureContext(A))
    assert result.index.low == 66
    assert result.index.high == 110
    assert result.label == "Illustrative exposure model, not measurement"


def test_sensitivity_multiplier_changes_bounds() -> None:
    adult = exposure_range(100, 1, "light", "walk", ExposureContext(A, "adult"))
    child = exposure_range(100, 1, "light", "walk", ExposureContext(A, "child"))
    assert child.index.low > adult.index.low
    assert child.sensitivity == 1.25


def test_relative_change_can_cross_zero() -> None:
    change = relative_change(Range(low=80, high=120), Range(low=70, high=130))
    assert change.low < 0 < change.high


def test_co2e_uses_occupancy_and_indicative_factors() -> None:
    factors = emission_factors()
    car = co2e_range(10, "car", factors, 2)
    cycle = co2e_range(10, "cycle", factors, 1)
    assert car.low == 600
    assert car.high == 1100
    assert cycle.low == 0 and cycle.high == 0
    assert factors["indicative"] is True
