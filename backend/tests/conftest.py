"""Shared fixtures. All external services are mocked; no live API calls in tests."""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app.api.deps import Services, create_services
from app.clients.open_meteo import AIR_URL, FORECAST_URL, GEOCODING_URL
from app.core.config import Settings
from app.core.rate_limit import limiter
from app.main import create_app
from tests.settings_factory import APP_ENV_VARS, make_settings

for _name in APP_ENV_VARS:
    os.environ.pop(_name, None)


@pytest.fixture(autouse=True)
def reset_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in APP_ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    limiter.reset()


def hourly_payload(pm: float = 120.0, hours: int = 72) -> dict[str, Any]:
    start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0) - timedelta(hours=24)
    times = [(start + timedelta(hours=i)).isoformat() for i in range(hours)]
    return {
        "hourly": {
            "time": times,
            "pm2_5": [pm] * hours,
            "pm10": [pm * 1.1] * hours,
            "nitrogen_dioxide": [50.0] * hours,
            "sulphur_dioxide": [40.0] * hours,
            "ozone": [30.0] * hours,
            "carbon_monoxide": [1000.0] * hours,
        }
    }


def weather_payload(hours: int = 72) -> dict[str, Any]:
    start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0) - timedelta(hours=24)
    times = [(start + timedelta(hours=i)).isoformat() for i in range(hours)]
    return {
        "hourly": {
            "time": times,
            "temperature_2m": [10.0] * hours,
            "relative_humidity_2m": [70.0] * hours,
            "wind_speed_10m": [4.0] * hours,
            "boundary_layer_height": [300.0] * hours,
        }
    }


@pytest.fixture
def config() -> Settings:
    return make_settings(
        mongodb_uri=None,
        groq_api_key=None,
        groq_model=None,
        llm_rate_limit_per_minute=3,
        llm_rate_limit_per_day=1000,
    )


@pytest.fixture
def services(config: Settings) -> Services:
    return create_services(config)


@pytest.fixture
def mock_apis() -> Any:
    with respx.mock(assert_all_called=False) as router:
        router.get(AIR_URL).mock(return_value=httpx.Response(200, json=hourly_payload()))
        router.get(FORECAST_URL).mock(return_value=httpx.Response(200, json=weather_payload()))
        router.get(GEOCODING_URL).mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "id": 1,
                            "name": "Delhi",
                            "latitude": 28.65,
                            "longitude": 77.23,
                            "country": "India",
                            "admin1": "Delhi",
                            "timezone": "Asia/Kolkata",
                        }
                    ]
                },
            )
        )
        yield router


@pytest.fixture
def client(
    config: Settings, services: Services, mock_apis: Any, monkeypatch: pytest.MonkeyPatch
) -> Any:
    monkeypatch.setattr("app.main.create_services", lambda _: services)
    app = create_app(config)
    with TestClient(app) as test_client:
        yield test_client


def household_body() -> dict[str, Any]:
    return {
        "location": {"display_name": "Delhi", "lat": 28.65, "lon": 77.23},
        "members": [
            {"id": "m1", "age_band": "adult", "sensitive": False},
            {"id": "m2", "age_band": "child", "sensitive": False},
        ],
        "routines": [
            {
                "id": "r1",
                "member_id": "m1",
                "activity": "work_commute",
                "duration_min": 60,
                "usual_start": "09:00",
                "window_start": "07:00",
                "window_end": "11:00",
                "mode": "car",
                "distance_km": 8,
                "flexible": True,
            },
            {
                "id": "r2",
                "member_id": "m2",
                "activity": "outdoor_play",
                "duration_min": 60,
                "usual_start": "16:00",
                "window_start": "06:00",
                "window_end": "20:00",
                "mode": "walk",
                "distance_km": 0,
                "flexible": True,
            },
        ],
        "housing": {
            "ventilation": "often",
            "gaps": True,
            "cooking_fuel": "biomass",
            "cooking_exhaust": False,
            "incense_or_coils": True,
            "dry_sweeping": True,
            "heating_type": "wood",
            "purifier": False,
            "indoor_smoking": False,
        },
        "community_code": "Green4U",
    }
