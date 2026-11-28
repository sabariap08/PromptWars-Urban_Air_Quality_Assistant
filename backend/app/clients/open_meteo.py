"""Typed HTTP clients for Open-Meteo. No keys are required for non-commercial use."""

from __future__ import annotations

from typing import Any, cast

import httpx

from app.core.config import settings

AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
AIR_VARIABLES = "pm2_5,pm10,nitrogen_dioxide,sulphur_dioxide,ozone,carbon_monoxide"
WEATHER_VARIABLES = "temperature_2m,relative_humidity_2m,wind_speed_10m,boundary_layer_height"
QueryParams = dict[str, str | int | float]


class ProviderError(Exception):
    """A provider call failed or returned unusable data."""


async def fetch_json(url: str, params: QueryParams, client: httpx.AsyncClient) -> dict[str, Any]:
    """Fetch a JSON object from a provider URL and typed query parameters.

    Raises:
        ProviderError: If the request fails or returns an unusable payload.

    """
    try:
        response = await client.get(url, params=params, timeout=settings.request_timeout_seconds)
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise ProviderError(type(exc).__name__) from exc
    if not isinstance(payload, dict):
        raise ProviderError("INVALID_JSON_OBJECT")
    if payload.get("error"):
        raise ProviderError("PROVIDER_ERROR")
    return cast(dict[str, Any], payload)


async def fetch_air(
    lat: float, lon: float, client: httpx.AsyncClient, timezone: str = "UTC"
) -> dict[str, Any]:
    """Fetch hourly air-quality variables for a coordinate and timezone."""
    return await fetch_json(
        AIR_URL,
        {
            "latitude": lat,
            "longitude": lon,
            "hourly": AIR_VARIABLES,
            "timezone": timezone,
            "forecast_days": 2,
            "past_days": 1,
        },
        client,
    )


async def fetch_weather(
    lat: float, lon: float, client: httpx.AsyncClient, timezone: str = "UTC"
) -> dict[str, Any]:
    """Fetch hourly weather variables for a coordinate and timezone."""
    return await fetch_json(
        FORECAST_URL,
        {
            "latitude": lat,
            "longitude": lon,
            "hourly": WEATHER_VARIABLES,
            "timezone": timezone,
            "forecast_days": 2,
        },
        client,
    )


async def search_locations(query: str, client: httpx.AsyncClient, count: int = 5) -> dict[str, Any]:
    """Fetch geocoding candidates for a query and return the raw JSON object."""
    return await fetch_json(
        GEOCODING_URL,
        {"name": query, "count": count, "language": "en", "format": "json"},
        client,
    )
