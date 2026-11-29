"""Mongo repository behavior without a live database."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any, cast

import pytest

from app.repositories.mongo import client as mongo_client
from app.repositories.mongo.client import MongoRepositories
from app.repositories.mongo.households import MongoHouseholds
from app.repositories.mongo.narrations import MongoNarrations
from app.repositories.mongo.snapshots import MongoSnapshots


class FakeCollection:
    def __init__(self, document: dict[str, Any] | None = None) -> None:
        self.document = document
        self.documents: list[dict[str, Any]] = []
        self.indexes: list[tuple[Any, dict[str, Any]]] = []
        self.updates: list[tuple[dict[str, Any], dict[str, Any], bool]] = []

    async def insert_one(self, document: dict[str, Any]) -> None:
        self.documents.append(document)

    async def find_one(self, _query: dict[str, Any]) -> dict[str, Any] | None:
        return self.document

    async def update_one(
        self,
        _query: dict[str, Any],
        update: dict[str, Any],
        upsert: bool = False,
    ) -> SimpleNamespace:
        self.updates.append((_query, update, upsert))
        return SimpleNamespace(modified_count=1)

    async def create_index(self, keys: Any, **options: Any) -> str:
        self.indexes.append((keys, options))
        return "index"


class FakeDatabase:
    def __init__(self) -> None:
        self.collections: dict[str, FakeCollection] = {}

    def __getitem__(self, name: str) -> FakeCollection:
        return self.collections.setdefault(name, FakeCollection())


class FakeClient:
    def __init__(self) -> None:
        self.database = FakeDatabase()
        self.closed = False

    def __getitem__(self, _name: str) -> FakeDatabase:
        return self.database

    async def close(self) -> None:
        self.closed = True


@pytest.mark.asyncio
async def test_mongo_client_indexes_and_close(monkeypatch: Any) -> None:
    fake_client = FakeClient()
    monkeypatch.setattr(mongo_client, "AsyncMongoClient", lambda *_args, **_kwargs: fake_client)
    repositories = MongoRepositories("mongodb://fake", "ua_test", 10, 20)

    await repositories.create_indexes()

    collections = fake_client.database.collections
    assert len(collections["households"].indexes) == 1
    assert len(collections["air_snapshots"].indexes) == 2
    assert len(collections["plans"].indexes) == 2
    assert len(collections["pledges"].indexes) == 2
    assert len(collections["narration_cache"].indexes) == 2

    await repositories.close()
    assert fake_client.closed is True


@pytest.mark.asyncio
async def test_household_repository_round_trip() -> None:
    moment = datetime.now(UTC)
    collection = FakeCollection()
    repository = MongoHouseholds(cast(Any, collection))
    household = {
        "id": "h1",
        "token_hash": "hash",
        "last_seen_at": (moment - timedelta(days=2)).isoformat(),
    }

    assert await repository.create(household) is household
    assert collection.documents[0]["_id"] == "h1"
    assert isinstance(collection.documents[0]["last_seen_at"], datetime)

    collection.document = {"_id": "h1", "last_seen_at": moment}
    fetched = await repository.get("h1")
    assert fetched is not None
    assert "_id" not in fetched
    assert fetched["last_seen_at"] == moment.isoformat()

    assert await repository.update("h1", {"token_hash": "new"}) is not None
    assert (
        await repository.update("h1", {"last_seen_at": (moment - timedelta(days=3)).isoformat()})
        is not None
    )
    assert isinstance(collection.updates[1][1]["$set"]["last_seen_at"], datetime)

    collection.document = {"_id": "h1", "last_seen_at": moment - timedelta(days=2)}
    assert await repository.touch_last_seen("h1") is True


@pytest.mark.asyncio
async def test_snapshot_repository_round_trip() -> None:
    moment = datetime.now(UTC)
    expiry = moment + timedelta(hours=1)
    collection = FakeCollection({"_id": "s", "key": "s", "expires_at": expiry})
    repository = MongoSnapshots(cast(Any, collection))

    assert await repository.get("s") == {"key": "s", "expires_at": expiry.isoformat()}

    await repository.put({"key": "s"})
    assert isinstance(collection.updates[0][1]["$set"]["expires_at"], datetime)

    await repository.put({"key": "s2", "expires_at": moment.isoformat()})
    assert collection.updates[1][1]["$set"]["expires_at"] == moment


@pytest.mark.asyncio
async def test_narration_repository_round_trip() -> None:
    collection = FakeCollection({"_id": "n", "key": "n", "output": {"summary": "ok"}})
    repository = MongoNarrations(cast(Any, collection))

    assert await repository.get("n") == {"key": "n", "output": {"summary": "ok"}}

    await repository.put("n", {"output": {"summary": "ok"}}, 60)
    stored = collection.updates[0][1]["$set"]
    assert stored["ttl_seconds"] == 60
    assert stored["mode"] == "fallback"
    assert isinstance(stored["expires_at"], datetime)
