"""P2-13: bounded in-memory stores with LRU eviction."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.core.config import Settings
from app.repositories.in_memory import (
    MemoryHouseholds,
    MemoryNarrations,
    MemoryPlans,
    MemoryPledges,
    MemoryRepositories,
    MemorySnapshots,
)

NOW = datetime(2026, 11, 27, tzinfo=UTC)


def snapshot(key: str) -> dict[str, Any]:
    return {"key": key, "payload": {"value": key}}


def pledge(action: str) -> dict[str, Any]:
    return {
        "community_code": "Green4U",
        "action_id": action,
        "household_ref": "ref",
        "iso_week": "2026-W48",
    }


@pytest.mark.asyncio
async def test_snapshot_store_evicts_least_recently_used_entry() -> None:
    store = MemorySnapshots(maxsize=2)
    await store.put(snapshot("a"))
    await store.put(snapshot("b"))
    assert await store.get("a") is not None
    await store.put(snapshot("c"))
    assert await store.get("b") is None
    assert await store.get("a") is not None
    assert await store.get("c") is not None
    assert len(store._data) == 2


@pytest.mark.asyncio
async def test_household_store_evicts_oldest_entry() -> None:
    store = MemoryHouseholds(maxsize=2)
    for name in ("a", "b", "c"):
        await store.create({"id": name, "token_hash": name})
    assert await store.get("a") is None
    assert await store.get("b") is not None
    assert await store.get("c") is not None
    assert len(store._data) == 2


@pytest.mark.asyncio
async def test_plan_store_evicts_oldest_household() -> None:
    store = MemoryPlans(maxsize=2)
    for name in ("a", "b", "c"):
        await store.put({"id": name, "household_id": name, "generated_at": NOW.isoformat()})
    assert await store.list_for_household("a") == []
    assert len(await store.list_for_household("b")) == 1
    assert len(await store.list_for_household("c")) == 1
    assert len(store._data) == 2


@pytest.mark.asyncio
async def test_plan_store_caps_history_per_household() -> None:
    store = MemoryPlans(maxsize=2)
    for index in range(3):
        await store.put(
            {
                "id": str(index),
                "household_id": "h1",
                "generated_at": (NOW + timedelta(hours=index)).isoformat(),
            }
        )
    plans = await store.list_for_household("h1", limit=10)
    assert [plan["id"] for plan in plans] == ["2", "1"]


@pytest.mark.asyncio
async def test_narration_store_evicts_oldest_entry() -> None:
    store = MemoryNarrations(maxsize=2)
    for name in ("a", "b", "c"):
        await store.put(name, {"summary": name}, ttl_seconds=60)
    assert await store.get("a") is None
    assert await store.get("b") is not None
    assert await store.get("c") is not None
    assert len(store._data) == 2


@pytest.mark.asyncio
async def test_pledge_store_evicts_oldest_and_allows_readd() -> None:
    store = MemoryPledges(maxsize=2)
    assert await store.add(pledge("a")) is True
    assert await store.add(pledge("b")) is True
    assert await store.add(pledge("c")) is True
    assert await store.aggregate("Green4U", "2026-W48") == {"b": 1, "c": 1}
    assert await store.add(pledge("a")) is True
    assert await store.aggregate("Green4U", "2026-W48") == {"c": 1, "a": 1}
    assert len(store._items) == 2


@pytest.mark.asyncio
async def test_narration_store_still_expires_entries(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = {"now": NOW}
    monkeypatch.setattr("app.repositories.in_memory.utc_now", lambda: clock["now"])
    store = MemoryNarrations(maxsize=2)
    await store.put("old", {"summary": "x"}, ttl_seconds=1)
    await store.put("fresh", {"summary": "y"}, ttl_seconds=3600)
    clock["now"] = NOW + timedelta(seconds=2)
    assert await store.get("old") is None
    assert await store.get("fresh") is not None


def test_memory_repository_size_is_configurable() -> None:
    repositories = MemoryRepositories(maxsize=7)
    assert repositories.households.maxsize == 7
    assert repositories.snapshots.maxsize == 7
    assert repositories.plans.maxsize == 7
    assert repositories.pledges.maxsize == 7
    assert repositories.narrations.maxsize == 7
    assert Settings(app_env="demo", _env_file=None).memory_repo_max_entries == 1000
