"""Location search via Open-Meteo geocoding with a small TTL cache."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import Services, get_config, get_services
from app.clients.open_meteo import ProviderError, search_locations
from app.core.cache import AsyncTTLCache
from app.core.config import Settings
from app.core.errors import ApiError
from app.schemas.api import LocationResult

router = APIRouter(prefix="/locations", tags=["locations"])
_cache = AsyncTTLCache(maxsize=256, ttl_seconds=86400)


@router.get("/search", response_model=list[LocationResult])
async def search(
    q: str = Query(min_length=2, max_length=80),
    services: Services = Depends(get_services),
    config: Settings = Depends(get_config),
) -> list[LocationResult]:
    """Return up to eight cached location matches for a normalized query.

    Raises:
        ApiError: If the geocoding provider fails in production; demo mode returns no matches.

    """
    key = q.strip().casefold()

    async def load() -> list[LocationResult]:
        """Load location matches from the provider with a provider-failure fallback."""
        try:
            payload = await search_locations(key, services.http_client)
        except ProviderError as exc:
            if config.app_env == "production":
                raise ApiError(
                    503, "PROVIDER_UNAVAILABLE", "Location provider unavailable"
                ) from exc
            return []
        return [LocationResult.model_validate(item) for item in payload.get("results", [])[:8]]

    return await _cache.get_or_create(key, load)
