from __future__ import annotations

import json
from pathlib import Path

from app.schemas.api import ForecastOut

FIXTURE = (
    Path(__file__).resolve().parents[3]
    / "frontend"
    / "src"
    / "test"
    / "fixtures"
    / "air_forecast.json"
)


def test_frontend_fixture_matches_forecast_contract() -> None:
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    forecast = ForecastOut.model_validate(payload)
    assert forecast.hours
    assert forecast.now_label
    first_hour = forecast.hours[0].model_dump()
    assert "values" not in first_hour
    assert {"timestamp", "pm2_5", "temperature_2m", "wind_speed_10m"} <= set(first_hour)
