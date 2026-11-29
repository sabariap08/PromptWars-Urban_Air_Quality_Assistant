"""Mongo expiry fields, BSON datetimes, daily touch and memory narration TTL."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.repositories.in_memory import MemoryHouseholds, MemoryNarrations
from app.repositories.mongo import (
    MongoHouseholds,
    MongoNarrations,
    MongoPlans,
    MongoPledges,
    MongoRepositories,
    MongoSnapshots,
)

FIXED = datetime(2026, 11, 27, 12, tzinfo=UTC)


class Result:
    modified_count = 1


class FakeCollection:
    def __init__(self) -> None:
        self.inserted: list[dict[str, Any]] = []
        self.updated: list[tuple[dict[str, Any], dict[str, Any], bool]] = []
        self.indexes: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    async def insert_one(self, document: dict[str, Any]) -> Result:
        self.inserted.append(document)
        return Result()

    async def update_one(
        self, filt: dict[str, Any], update: dict[str, Any], upsert: bool = False
    ) -> Result:
        self.updated.append((filt, update, upsert))
        return Result()

    async def create_index(self, *keys: Any, **options: Any) -> None:
        self.indexes.append((keys, options))


@pytest.fixture
def mongo_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.repositories.mongo.utc_now", lambda: FIXED)


@pytest.mark.asyncio
async def test_mongo_writes_store_datetime_expiry(mongo_clock: None) -> None:
    del mongo_clock
    snapshots = FakeCollection()
    plans = FakeCollection()
    pledges = FakeCollection()
    narrations = FakeCollection()

    await MongoSnapshots(snapshots).put(
        {"key": "s1", "expires_at": (FIXED + timedelta(hours=2)).isoformat()}
    )
    await MongoPlans(plans).put(
        {"id": "p1", "household_id": "h1", "generated_at": FIXED.isoformat()}
    )
    await MongoPledges(pledges).add(
        {
            "pledge_id": "p1",
            "community_code": "Green4U",
            "action_id": "IN-VENT-001",
            "iso_week": "2026-W48",
            "household_ref": "ref",
        }
    )
    await MongoNarrations(narrations).put("n1", {"output": {}}, 90)

    snapshot_set = snapshots.updated[0][1]["$set"]
    assert isinstance(snapshot_set["expires_at"], datetime)
    assert isinstance(plans.inserted[0]["expires_at"], datetime)
    assert isinstance(pledges.inserted[0]["expires_at"], datetime)
    assert narrations.updated[0][1]["$set"]["expires_at"] == FIXED + timedelta(seconds=90)


@pytest.mark.asyncio
async def test_mongo_household_last_seen_is_datetime_and_touched_daily(
    mongo_clock: None,
) -> None:
    del mongo_clock
    collection = FakeCollection()
    repository = MongoHouseholds(collection)
    await repository.create({"id": "h1", "last_seen_at": FIXED.isoformat()})

    assert isinstance(collection.inserted[0]["last_seen_at"], datetime)

    assert await repository.touch_last_seen("h1", at=FIXED) is True
    filt, update, _ = collection.updated[-1]
    assert isinstance(filt["$or"][0]["last_seen_at"]["$lt"], datetime)
    assert update["$set"]["last_seen_at"] == FIXED


@pytest.mark.asyncio
async def test_memory_household_touch_is_limited_to_once_per_day() -> None:
    repository = MemoryHouseholds()
    await repository.create(
        {"id": "h1", "token_hash": "x", "last_seen_at": (FIXED - timedelta(days=2)).isoformat()}
    )

    assert await repository.touch_last_seen("h1", at=FIXED) is True
    assert await repository.touch_last_seen("h1", at=FIXED + timedelta(hours=12)) is False
    assert await repository.touch_last_seen("h1", at=FIXED + timedelta(hours=25)) is True


@pytest.mark.asyncio
async def test_memory_narrations_expire(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = {"now": FIXED}
    monkeypatch.setattr("app.repositories.in_memory.utc_now", lambda: clock["now"])
    repository = MemoryNarrations()
    await repository.put("n1", {"output": {"summary": "x"}}, ttl_seconds=10)

    assert await repository.get("n1") is not None
    clock["now"] = FIXED + timedelta(seconds=11)
    assert await repository.get("n1") is None


@pytest.mark.asyncio
async def test_mongo_pledge_index_includes_action_id() -> None:
    repositories = object.__new__(MongoRepositories)
    repositories.households = MongoHouseholds(FakeCollection())
    repositories.snapshots = MongoSnapshots(FakeCollection())
    repositories.plans = MongoPlans(FakeCollection())
    pledges = FakeCollection()
    repositories.pledges = MongoPledges(pledges)
    repositories.narrations = MongoNarrations(FakeCollection())

    await repositories.create_indexes()

    unique_keys = [
        {name for name, _ in keys[0]}
        for keys, options in pledges.indexes
        if options.get("unique") and isinstance(keys[0], list)
    ]
    assert {"community_code", "action_id", "household_ref", "iso_week"} in unique_keys
