"""Outlook horizon wording and winter-smog persistence regression tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from app.domain.aqi import compute_cpcb_style_aqi
from app.domain.models import HourPoint
from app.services.data_store import breakpoints

BP = breakpoints()
ZONE = ZoneInfo("Asia/Kolkata")
REFERENCE = datetime(2026, 11, 28, 18, 0, tzinfo=ZONE).astimezone(UTC)


def hourly_points(pm25: float) -> list[HourPoint]:
    values = {
        "pm2_5": pm25,
        "pm10": 40.0,
        "nitrogen_dioxide": 20.0,
        "sulphur_dioxide": 20.0,
        "ozone": 10.0,
        "carbon_monoxide": 500.0,
    }
    return [
        HourPoint(timestamp=REFERENCE + timedelta(hours=offset), values=dict(values))
        for offset in range(-24, 24)
    ]


def test_outlook_names_tomorrow_morning_explicitly() -> None:
    result = compute_cpcb_style_aqi(
        hourly_points(20.0), BP, 1.0, now=REFERENCE, timezone="Asia/Kolkata", include_outlook=True
    )
    assert result.outlook is not None
    assert result.outlook.explicit_horizon is not None
    assert result.outlook.explicit_horizon.startswith("tomorrow morning")
    assert result.outlook.horizon_label == result.outlook.explicit_horizon


def test_lingering_smog_is_labeled_and_bounded() -> None:
    result = compute_cpcb_style_aqi(
        hourly_points(250.0), BP, 1.0, now=REFERENCE, timezone="Asia/Kolkata", include_outlook=True
    )
    assert result.outlook is not None
    assert result.outlook.lingering_hours is not None
    assert result.outlook.lingering_hours >= 3
    assert result.outlook.lingering_note is not None
    assert "Winter-smog context" in result.outlook.lingering_note


def test_clean_outlook_has_no_lingering_note() -> None:
    result = compute_cpcb_style_aqi(
        hourly_points(20.0), BP, 1.0, now=REFERENCE, timezone="Asia/Kolkata", include_outlook=True
    )
    assert result.outlook is not None
    assert result.outlook.lingering_hours is None
    assert result.outlook.lingering_note is None
