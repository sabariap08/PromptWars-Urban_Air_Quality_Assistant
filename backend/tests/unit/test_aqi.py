"""CPCB-style AQI interpolation, categories and minimum-pollutant rules."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.domain.aqi import category_for, compute_cpcb_style_aqi, interpolate
from app.domain.models import HourPoint
from app.services.data_store import breakpoints

BP = breakpoints()


def hours(values: dict[str, float], count: int = 24) -> list[HourPoint]:
    start = datetime(2026, 11, 27, tzinfo=UTC)
    return [
        HourPoint(
            timestamp=start + timedelta(hours=index),
            values={name: float(value) for name, value in values.items()},
        )
        for index in range(count)
    ]


def test_pm25_interpolation_matches_cpcb_example() -> None:
    bands = BP["pollutants"]["pm2_5"]["bands"]
    assert interpolate(30, bands) == 50
    assert interpolate(45, bands) == 75
    assert interpolate(60, bands) == 100
    assert interpolate(120, bands) == 300
    assert interpolate(251, bands) == 401


def test_category_edges() -> None:
    categories = BP["categories"]
    assert category_for(50, categories) == ("Good", "good")
    assert category_for(51, categories)[1] == "satisfactory"
    assert category_for(400, categories)[1] == "very_poor"
    assert category_for(401, categories)[1] == "severe"


def test_overall_aqi_is_worst_sub_index() -> None:
    result = compute_cpcb_style_aqi(
        hours(
            {
                "pm2_5": 45,
                "pm10": 40,
                "nitrogen_dioxide": 20,
                "sulphur_dioxide": 20,
                "ozone": 10,
                "carbon_monoxide": 500,
            }
        ),
        BP,
        1.0,
    )
    assert result.value == 75
    assert result.dominant_pollutant == "pm2_5"
    assert result.label == "CPCB-style AQI, indicative (modeled)"


def test_missing_pollutants_are_not_reported_as_aqi() -> None:
    result = compute_cpcb_style_aqi(hours({"pm2_5": 45, "pm10": 40}), BP, 0.5)
    assert result.value is None
    assert "fewer than three" in result.reasons[0]


def test_no_pm_blocks_aqi_even_with_three_gases() -> None:
    result = compute_cpcb_style_aqi(
        hours({"nitrogen_dioxide": 20, "sulphur_dioxide": 20, "ozone": 10}), BP, 1.0
    )
    assert result.value is None


def test_open_ended_final_band_is_reported_as_saturated() -> None:
    result = compute_cpcb_style_aqi(
        hours(
            {
                "pm2_5": 400,
                "pm10": 40,
                "nitrogen_dioxide": 20,
                "sulphur_dioxide": 20,
                "ozone": 10,
                "carbon_monoxide": 500,
            }
        ),
        BP,
        1.0,
    )
    assert result.value == 401
    assert result.sub_indices["pm2_5"] == 401
    assert any("saturat" in reason.lower() for reason in result.reasons)
    assert "saturat" in BP["note"].lower()


def test_co_converted_from_ug_to_mg() -> None:
    result = compute_cpcb_style_aqi(
        hours(
            {
                "pm2_5": 10,
                "pm10": 20,
                "nitrogen_dioxide": 10,
                "sulphur_dioxide": 10,
                "ozone": 10,
                "carbon_monoxide": 2000,
            }
        ),
        BP,
        1.0,
    )
    assert result.sub_indices["carbon_monoxide"] == 100
    assert result.value == 100
