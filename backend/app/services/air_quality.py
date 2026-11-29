"""Forecast retrieval, validation, provenance, caching and labeled demo fallback."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import cast

import httpx

from app.clients.open_meteo import ProviderError, fetch_air, fetch_weather
from app.core.cache import AsyncTTLCache
from app.core.config import Settings
from app.core.errors import ApiError
from app.domain.models import ValidationReport
from app.domain.time_windows import as_utc, resolve_timezone
from app.domain.validation import validate_forecast
from app.repositories.interfaces import Repositories
from app.services._air_payload import (
    PayloadInputs,
    SnapshotInputs,
    build_payload,
    build_snapshot,
    collect_warnings,
    compute_payload_aqi,
)
from app.services._air_sample import build_sample_payload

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
    return build_sample_payload(lat, lon, zone, reference)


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

    async def _fetch(
        self, lat: float, lon: float, timezone_name: str, fetched_at: datetime
    ) -> tuple[dict[str, object], dict[str, object], bool]:
        """Fetch modeled data, falling back to the labeled sample outside production."""
        try:
            air, weather = await asyncio.gather(
                fetch_air(lat, lon, self.client, timezone_name),
                fetch_weather(lat, lon, self.client, timezone_name),
            )
        except ProviderError as exc:
            self.last_provider_error = str(exc)
            if self.config.app_env == "production":
                raise ApiError(
                    503, "PROVIDER_UNAVAILABLE", "Forecast provider is unavailable"
                ) from exc
            air_weather = sample_payload(lat, lon, timezone_name, fetched_at)
            return (
                cast(dict[str, object], air_weather["air"]),
                cast(dict[str, object], air_weather["weather"]),
                True,
            )
        else:
            self.last_provider_error = None
            return air, weather, False

    def _payload(
        self,
        lat: float,
        lon: float,
        timezone_name: str,
        defaulted: bool,
        warning: str | None,
        fetched_at: datetime,
        report: ValidationReport,
        sample_used: bool,
    ) -> dict[str, object]:
        """Validate fetched series and assemble the enriched forecast payload."""
        zone, _, _ = resolve_timezone(timezone_name)
        return build_payload(
            PayloadInputs(
                lat,
                lon,
                timezone_name,
                defaulted,
                fetched_at,
                zone,
                report,
                compute_payload_aqi(report, fetched_at, timezone_name),
                collect_warnings(report, warning),
                sample_used,
                SAMPLE_SOURCE if sample_used else MODEL_SOURCE,
            )
        )

    def _snapshot(
        self,
        key: str,
        payload: dict[str, object],
        report: ValidationReport,
        fetched_at: datetime,
        sample_used: bool,
    ) -> dict[str, object]:
        """Assemble the repository snapshot derived from an enriched payload."""
        return build_snapshot(
            SnapshotInputs(
                key, payload, report, fetched_at, sample_used, self.config.forecast_ttl_seconds
            )
        )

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
        air, weather, sample_used = await self._fetch(lat, lon, timezone_name, fetched_at)
        report = validate_forecast(air, weather, timezone_name)
        payload = self._payload(
            lat, lon, timezone_name, defaulted, warning, fetched_at, report, sample_used
        )
        self.last_fetched_at = fetched_at
        snapshot = self._snapshot(key, payload, report, fetched_at, sample_used)
        await self.repositories.snapshots.put(snapshot)
        return payload

    @staticmethod
    def _parse(value: str | datetime) -> datetime:
        return as_utc(value if isinstance(value, datetime) else datetime.fromisoformat(value))

    def _fresh(self, stored: dict[str, object]) -> bool:
        try:
            return self._parse(cast(str | datetime, stored["expires_at"])) > utc_now()
        except (KeyError, TypeError, ValueError):
            return False
