"""Forecast retrieval, validation, provenance, caching and labeled demo fallback."""

from __future__ import annotations

import asyncio
import math
from datetime import UTC, datetime, timedelta
from typing import cast

import httpx

from app.clients.open_meteo import ProviderError, fetch_air, fetch_weather
from app.core.cache import AsyncTTLCache
from app.core.config import Settings
from app.core.errors import ApiError
from app.domain.aqi import compute_cpcb_style_aqi
from app.domain.time_windows import (
    abbreviation,
    as_utc,
    format_local,
    local_iso,
    resolve_timezone,
)
from app.domain.validation import validate_forecast
from app.repositories.interfaces import Repositories
from app.services.data_store import breakpoints

SAMPLE_SOURCE = "Local synthetic sample scenario (not a live reading)"
MODEL_SOURCE = "Open-Meteo Air Quality API (CAMS modeled forecast)"


def utc_now() -> datetime:
    """Return the current UTC instant for forecast timestamps."""
    return datetime.now(UTC)


def sample_payload(
    lat: float, lon: float, timezone: str | None = None, now: datetime | None = None
) -> dict[str, object]:
    """Deterministic, clearly labeled sample used only when live modeled data is unavailable."""
    zone, _, _ = resolve_timezone(timezone)
    reference = as_utc(now) if now is not None else utc_now()
    start = reference.astimezone(zone).replace(minute=0, second=0, microsecond=0) - timedelta(
        hours=23
    )
    times: list[str] = []
    values: dict[str, list[float]] = {
        key: []
        for key in (
            "pm2_5",
            "pm10",
            "nitrogen_dioxide",
            "sulphur_dioxide",
            "ozone",
            "carbon_monoxide",
        )
    }
    values.update(
        {
            key: []
            for key in (
                "temperature_2m",
                "relative_humidity_2m",
                "wind_speed_10m",
                "boundary_layer_height",
            )
        }
    )
    for offset in range(48):
        stamp = start + timedelta(hours=offset)
        times.append(local_iso(stamp, zone))
        daily = math.cos((stamp.hour - 15) * math.pi / 12)
        pm25 = max(25.0, 105.0 + 65.0 * daily)
        values["pm2_5"].append(round(pm25, 1))
        values["pm10"].append(round(pm25 * 1.08, 1))
        values["nitrogen_dioxide"].append(round(35 + 25 * daily, 1))
        values["sulphur_dioxide"].append(round(22 + 15 * daily, 1))
        values["ozone"].append(round(max(2.0, 30 + 45 * -daily), 1))
        values["carbon_monoxide"].append(round(900 + 700 * daily, 1))
        values["temperature_2m"].append(round(10 + 6 * -daily, 1))
        values["relative_humidity_2m"].append(round(min(95, 65 + 20 * daily), 1))
        values["wind_speed_10m"].append(round(max(0.5, 4 - 2 * daily), 1))
        values["boundary_layer_height"].append(round(max(20, 500 + 350 * -daily), 1))
    air = {"hourly": {"time": times, **{key: values[key] for key in list(values)[:6]}}}
    weather = {"hourly": {"time": times, **{key: values[key] for key in list(values)[6:]}}}
    return {"air": air, "weather": weather, "location": {"lat": lat, "lon": lon}}


class AirQualityService:
    """Two-tier cache: memory for coalescing, repository snapshot for persistence."""

    def __init__(
        self, repositories: Repositories, config: Settings, client: httpx.AsyncClient | None = None
    ) -> None:
        """Create an air service with repository persistence and a shared HTTP client."""
        self.repositories = repositories
        self.config = config
        self.client = client or httpx.AsyncClient()
        self.cache = AsyncTTLCache(maxsize=128, ttl_seconds=config.forecast_ttl_seconds)
        self.last_fetched_at: datetime | None = None
        self.last_provider_error: str | None = None

    async def get_forecast(
        self,
        lat: float,
        lon: float,
        timezone: str | None = None,
        now: datetime | None = None,
    ) -> dict[str, object]:
        """Return a validated forecast for coordinates, reusing memory and stored snapshots.

        Raises:
            ApiError: If the provider fails in production.

        """
        zone, defaulted, warning = resolve_timezone(timezone)
        bucket = as_utc(now).strftime("%Y%m%d%H") if now is not None else "live"
        key = f"air:{round(lat, 1)}:{round(lon, 1)}:{zone.key}:{bucket}"

        async def load() -> dict[str, object]:
            """Load or build the forecast payload for a single cache key."""
            return await self._load(key, lat, lon, zone.key, defaulted, warning, now)

        return await self.cache.get_or_create(key, load)

    async def _load(
        self,
        key: str,
        lat: float,
        lon: float,
        timezone_name: str,
        defaulted: bool,
        warning: str | None,
        now: datetime | None,
    ) -> dict[str, object]:
        stored = await self.repositories.snapshots.get(key)
        if stored and self._fresh(stored):
            self.last_fetched_at = self._parse(cast(str, stored["fetched_at"]))
            return cast(dict[str, object], stored["payload"])
        fetched_at = as_utc(now) if now is not None else utc_now()
        sample_used = False
        try:
            air, weather = await asyncio.gather(
                fetch_air(lat, lon, self.client, timezone_name),
                fetch_weather(lat, lon, self.client, timezone_name),
            )
            self.last_provider_error = None
        except ProviderError as exc:
            self.last_provider_error = str(exc)
            if self.config.app_env == "production":
                raise ApiError(
                    503, "PROVIDER_UNAVAILABLE", "Forecast provider is unavailable"
                ) from exc
            air_weather = sample_payload(lat, lon, timezone_name, fetched_at)
            air = cast(dict[str, object], air_weather["air"])
            weather = cast(dict[str, object], air_weather["weather"])
            sample_used = True
        report = validate_forecast(air, weather, timezone_name)
        zone, _, _ = resolve_timezone(timezone_name)
        aqi = compute_cpcb_style_aqi(
            report.hours,
            breakpoints(),
            report.completeness,
            now=fetched_at,
            timezone=timezone_name,
            include_outlook=True,
        )
        warnings = report.errors[:20] + (report.suspect[:10] if report.suspect else [])
        if warning:
            warnings.append(warning)
        payload = {
            "location": {
                "lat": round(lat, 1),
                "lon": round(lon, 1),
                "timezone": timezone_name,
                "timezone_defaulted": defaulted,
            },
            "fetched_at": local_iso(fetched_at, zone),
            "fetched_at_label": format_local(fetched_at, zone),
            "timezone": timezone_name,
            "timezone_defaulted": defaulted,
            "timezone_abbreviation": abbreviation(fetched_at, zone),
            "provenance": "estimated" if sample_used else "modeled",
            "source": SAMPLE_SOURCE if sample_used else MODEL_SOURCE,
            "completeness": report.completeness,
            "aqi": aqi.model_dump(mode="json"),
            "hours": [
                {
                    "timestamp": local_iso(point.timestamp, zone),
                    **point.values,
                    "suspect": point.suspect,
                }
                for point in report.hours
            ],
            "warnings": warnings,
            "demo": sample_used,
        }
        self.last_fetched_at = fetched_at
        snapshot = {
            "key": key,
            "provider": "open-meteo" if not sample_used else "sample",
            "fetched_at": payload["fetched_at"],
            "provenance": payload["provenance"],
            "completeness": report.completeness,
            "hours": payload["hours"],
            "expires_at": (
                fetched_at + timedelta(seconds=self.config.forecast_ttl_seconds)
            ).isoformat(),
            "payload": payload,
        }
        await self.repositories.snapshots.put(snapshot)
        return payload

    @staticmethod
    def _parse(value: str) -> datetime:
        return datetime.fromisoformat(value)

    def _fresh(self, stored: dict[str, object]) -> bool:
        try:
            return self._parse(cast(str, stored["expires_at"])) > utc_now()
        except (KeyError, ValueError):
            return False
