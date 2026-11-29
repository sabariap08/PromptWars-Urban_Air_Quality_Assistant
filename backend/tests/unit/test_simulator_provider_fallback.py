"""Simulator trade-offs and labeled provider-failure behavior."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
import respx

from app.api.deps import Services, _build_repositories
from app.clients.open_meteo import AIR_URL, FORECAST_URL
from app.core.errors import ApiError
from app.repositories.in_memory import MemoryRepositories
from app.services.air_quality import SAMPLE_SOURCE, AirQualityService
from app.services.simulator import SimulationRequest
from tests.conftest import household_body
from tests.settings_factory import make_settings

HOUSEHOLD_ID = "h1"
NOW = datetime(2026, 11, 27, 9, tzinfo=UTC)


async def store_household(services: Services) -> None:
    household = household_body()
    household["id"] = HOUSEHOLD_ID
    await services.repositories.households.create(household)


@pytest.mark.asyncio
async def test_simulator_compares_modes_with_grounded_difference(
    services: Services, mock_apis: Any
) -> None:
    del mock_apis
    await store_household(services)
    request = SimulationRequest("car", "metro", 8, now=NOW)
    result = await services.simulator.simulate(HOUSEHOLD_ID, "r1", request)
    assert result["household_id"] == HOUSEHOLD_ID
    assert result["routine_id"] == "r1"
    assert {item["mode"] for item in result["modes"]} == {"car", "metro"}
    assert [item["rank"] for item in result["modes"]] == [1, 2]
    assert all("not a safety rating" in item["note"] for item in result["modes"])
    difference = result["difference"]
    assert difference["exposure_low_change"] <= difference["exposure_high_change"]
    assert difference["co2e_low_change_g"] <= difference["co2e_high_change_g"]
    assert difference["time_min_change"] == (
        result["modes"][1]["time_min"] - result["modes"][0]["time_min"]
    )
    assert difference["co2e_high_change_g"] != 0
    assert result["timezone"] == "Asia/Kolkata"
    assert result["timezone_defaulted"] is True
    assert len(result["limitations"]) >= 3


@pytest.mark.asyncio
async def test_simulator_rejects_unknown_household_and_routine(services: Services) -> None:
    with pytest.raises(ApiError) as missing_household:
        await services.simulator.simulate("missing", "r1", SimulationRequest("car", "metro", 8))
    assert missing_household.value.status_code == 404
    assert missing_household.value.code == "NOT_FOUND"
    await store_household(services)
    with pytest.raises(ApiError) as missing_routine:
        await services.simulator.simulate(
            HOUSEHOLD_ID, "missing", SimulationRequest("car", "metro", 8)
        )
    assert missing_routine.value.code == "NOT_FOUND"
    assert "Routine not found" in missing_routine.value.message


@pytest.mark.asyncio
async def test_demo_provider_failure_uses_labeled_sample_and_caches_it() -> None:
    config = make_settings(app_env="demo")
    async with httpx.AsyncClient() as client:
        service = AirQualityService(MemoryRepositories(), config, client)
        with respx.mock(assert_all_called=False) as router:
            air_route = router.get(AIR_URL).mock(return_value=httpx.Response(503))
            weather_route = router.get(FORECAST_URL).mock(return_value=httpx.Response(503))
            payload = await service.get_forecast(28.6, 77.2, timezone="Asia/Kolkata", now=NOW)
            calls_after_first = (air_route.call_count, weather_route.call_count)
            cached = await service.get_forecast(28.6, 77.2, timezone="Asia/Kolkata", now=NOW)
    assert cached == payload
    assert (air_route.call_count, weather_route.call_count) == calls_after_first
    assert payload["demo"] is True
    assert payload["provenance"] == "estimated"
    assert payload["source"] == SAMPLE_SOURCE
    assert payload["hours"]
    assert payload["aqi"]["value"] is not None
    assert service.last_provider_error == "HTTPStatusError"
    assert payload["timezone"] == "Asia/Kolkata"


@pytest.mark.asyncio
async def test_production_provider_failure_raises_safe_error() -> None:
    config = make_settings(
        app_env="production",
        allowed_origins="https://app.example",
        groq_api_key=secrets.token_urlsafe(24),
        groq_model="llama-3.1-8b-instant",
        mongodb_uri="mongodb://localhost:27017",
        community_hmac_secret=secrets.token_urlsafe(16),
    )
    async with httpx.AsyncClient() as client:
        service = AirQualityService(MemoryRepositories(), config, client)
        with respx.mock(assert_all_called=False) as router:
            router.get(AIR_URL).mock(return_value=httpx.Response(503))
            router.get(FORECAST_URL).mock(return_value=httpx.Response(503))
            with pytest.raises(ApiError) as error:
                await service.get_forecast(28.6, 77.2, timezone="Asia/Kolkata", now=NOW)
    assert error.value.status_code == 503
    assert error.value.code == "PROVIDER_UNAVAILABLE"
    assert error.value.message == "Forecast provider is unavailable"
    assert service.last_provider_error == "HTTPStatusError"


def test_mongodb_db_setting_is_supported() -> None:
    config = make_settings(mongodb_uri=None, mongodb_db="urban_air")
    assert config.mongodb_db == "urban_air"


def test_mongo_repository_receives_bounded_timeouts(monkeypatch: Any) -> None:
    captured: dict[str, object] = {}

    class FakeMongo:
        def __init__(self, uri: str, db_name: str, **options: object) -> None:
            captured.update({"uri": uri, "db_name": db_name, **options})

    monkeypatch.setattr("app.api.deps.MongoRepositories", FakeMongo)
    config = make_settings(
        mongodb_uri="mongodb://localhost:27017",
        mongodb_db="urban_air",
        mongodb_server_selection_timeout_ms=9000,
        mongodb_connect_timeout_ms=8000,
    )
    _build_repositories(config)
    assert captured == {
        "uri": "mongodb://localhost:27017",
        "db_name": "urban_air",
        "server_selection_timeout_ms": 9000,
        "connect_timeout_ms": 8000,
    }
