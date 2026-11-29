"""Mongo pledge dedupe behavior without a live database."""

from __future__ import annotations

from typing import Any, cast

import pytest
from pymongo.errors import DuplicateKeyError

from app.repositories.mongo.pledges import MongoPledges

PLEDGE: dict[str, Any] = {
    "pledge_id": "p1",
    "community_code": "Green4U",
    "action_id": "IN-VENT-001",
    "iso_week": "2026-W48",
    "household_ref": "ref-1",
}


class FakeCollection:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.documents: list[dict[str, Any]] = []
        self.pipeline: list[dict[str, Any]] = []

    async def insert_one(self, document: dict[str, Any]) -> None:
        if self.error:
            raise self.error
        self.documents.append(document)

    async def aggregate(self, pipeline: list[dict[str, Any]]) -> FakeCursor:
        self.pipeline = pipeline
        return FakeCursor()


class FakeCursor:
    async def to_list(self, length: int) -> list[dict[str, Any]]:
        del length
        return []


@pytest.mark.asyncio
async def test_duplicate_pledge_is_not_counted() -> None:
    collection = FakeCollection(DuplicateKeyError("E11000 duplicate key"))

    assert await MongoPledges(collection).add(PLEDGE) is False
    assert collection.documents == []


@pytest.mark.asyncio
async def test_other_insert_errors_are_propagated() -> None:
    collection = FakeCollection(RuntimeError("database unavailable"))

    with pytest.raises(RuntimeError, match="database unavailable"):
        await MongoPledges(collection).add(PLEDGE)


@pytest.mark.asyncio
async def test_operator_like_values_never_become_query_keys() -> None:
    collection = FakeCollection()
    pledge = {**PLEDGE, "action_id": "$where"}
    repository = MongoPledges(cast(Any, collection))

    assert await repository.add(pledge) is True
    assert await repository.aggregate("Green4U", PLEDGE["iso_week"]) == {}

    assert "$where" not in collection.documents[0]
    assert collection.documents[0]["action_id"] == "$where"
    assert collection.pipeline[0]["$match"] == {
        "community_code": "Green4U",
        "iso_week": PLEDGE["iso_week"],
    }
