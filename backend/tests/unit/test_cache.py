"""Cache coalescing and persistence-layer cache reuse."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
import respx

from app.api.deps import Services
from app.clients.open_meteo import AIR_URL
from app.core.cache import AsyncTTLCache, stable_hash


@pytest.mark.asyncio
async def test_concurrent_identical_requests_share_one_factory_call() -> None:
    cache = AsyncTTLCache(ttl_seconds=60)
    calls = 0

    async def factory() -> int:
        nonlocal calls
        calls += 1
        await asyncio.sleep(0.02)
        return calls

    results = await asyncio.gather(*(cache.get_or_create("same", factory) for _ in range(5)))
    assert results == [1, 1, 1, 1, 1]
    assert calls == 1


@pytest.mark.asyncio
async def test_forecast_cache_prevents_second_provider_call(
    services: Services, mock_apis: respx.MockRouter
) -> None:
    first, second = await asyncio.gather(
        services.air.get_forecast(28.6, 77.2),
        services.air.get_forecast(28.6, 77.2),
    )
    assert first == second
    route = mock_apis.get(AIR_URL)
    assert route.calls.call_count == 1


def test_stable_hash_is_order_independent() -> None:
    assert stable_hash({"a": 1, "b": 2}) == stable_hash({"b": 2, "a": 1})


def test_snapshot_freshness_accepts_native_mongo_datetime(services: Services) -> None:
    future = datetime.now(UTC) + timedelta(hours=1)
    assert services.air._fresh({"expires_at": future}) is True
