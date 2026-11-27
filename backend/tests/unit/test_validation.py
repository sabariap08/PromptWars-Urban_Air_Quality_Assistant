"""Validation of provider payloads, array lengths, negatives and transport failures."""

from __future__ import annotations

import httpx
import pytest
import respx

from app.clients.open_meteo import AIR_URL, ProviderError, fetch_air, fetch_json
from app.domain.validation import validate_forecast
from tests.conftest import hourly_payload, weather_payload


def test_equal_lengths_and_completeness() -> None:
    report = validate_forecast(hourly_payload(), weather_payload())
    assert not report.errors
    assert report.completeness == 1.0
    assert len(report.hours) == 72
    assert report.hours[0].timestamp.tzinfo is not None


def test_wrong_lengths_and_nulls_are_reported() -> None:
    air = hourly_payload()
    air["hourly"]["pm2_5"] = [50.0, 60.0]
    air["hourly"]["pm10"][0] = None
    report = validate_forecast(air, weather_payload())
    assert any("unequal array" in error for error in report.errors)
    assert 0.0 < report.completeness < 1.0


def test_negative_and_suspect_values() -> None:
    air = hourly_payload()
    air["hourly"]["pm2_5"][0] = -3
    air["hourly"]["pm10"][1] = 99999
    report = validate_forecast(air, weather_payload())
    assert any("negative" in error for error in report.errors)
    assert any("suspect high" in error for error in report.errors)
    assert report.hours[0].values["pm2_5"] is None
    assert report.hours[1].values["pm10"] == 99999
    assert len(report.suspect) == 1


def test_malformed_timestamps_are_skipped() -> None:
    air = hourly_payload()
    air["hourly"]["time"][0] = "not-a-date"
    report = validate_forecast(air, weather_payload())
    assert any("invalid timestamp" in error for error in report.errors)
    assert len(report.hours) == 71


@pytest.mark.asyncio
async def test_malformed_json_and_http_errors_raise_provider_error() -> None:
    with respx.mock:
        respx.get(AIR_URL).mock(return_value=httpx.Response(200, text="not json"))
        async with httpx.AsyncClient() as client:
            with pytest.raises(ProviderError):
                await fetch_air(28.6, 77.2, client)
    with respx.mock:
        respx.get(AIR_URL).mock(return_value=httpx.Response(503))
        async with httpx.AsyncClient() as client:
            with pytest.raises(ProviderError):
                await fetch_air(28.6, 77.2, client)


@pytest.mark.asyncio
async def test_timeout_is_wrapped() -> None:
    with respx.mock:
        respx.get("https://example.test/data").mock(side_effect=httpx.TimeoutException("slow"))
        async with httpx.AsyncClient() as client:
            with pytest.raises(ProviderError):
                await fetch_json("https://example.test/data", {}, client)
