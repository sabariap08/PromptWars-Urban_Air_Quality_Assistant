"""Narration cache record compatibility and Mongo cache flattening."""

from __future__ import annotations

from typing import Any

import pytest

from app.repositories.in_memory import MemoryNarrations
from app.repositories.mongo.narrations import MongoNarrations
from app.services.llm.narrator import NarrationService
from tests.settings_factory import make_settings

OUTPUT = {
    "summary": "Delhi AQI is severe; shift the commute.",
    "items": [],
    "caveats": [],
    "followups": [],
}


class FakeCollection:
    def __init__(self) -> None:
        self.updates: list[dict[str, Any]] = []

    async def update_one(
        self, filt: dict[str, Any], update: dict[str, Any], upsert: bool = False
    ) -> None:
        self.updates.append(update)


@pytest.mark.asyncio
async def test_legacy_double_wrapped_cache_is_read() -> None:
    service = NarrationService(MemoryNarrations(), make_settings(app_env="demo"))
    cached = {"output": {"output": OUTPUT, "mode": "ai", "reason_code": None}}
    output, mode, reason = await service._cached(cached)
    assert output.summary == OUTPUT["summary"]
    assert mode == "ai"
    assert reason is None


@pytest.mark.asyncio
async def test_mongo_narration_put_flattens_payload() -> None:
    collection = FakeCollection()
    payload = {"output": OUTPUT, "mode": "ai", "reason_code": None}
    await MongoNarrations(collection).put("key", payload, 90)
    record = collection.updates[0]["$set"]
    assert record["output"] == OUTPUT
    assert record["mode"] == "ai"
    assert "output" not in record["output"]
