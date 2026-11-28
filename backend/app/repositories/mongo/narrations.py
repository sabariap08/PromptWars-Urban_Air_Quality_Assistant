"""Mongo narration cache repository."""

from __future__ import annotations

from typing import cast

from pymongo.asynchronous.collection import AsyncCollection

from app.repositories import mongo as _mongo

from .documents import Document


class MongoNarrations:
    """Mongo-backed cache for narration output."""

    def __init__(self, collection: AsyncCollection[Document]) -> None:
        """Use a Mongo collection for narration cache documents."""
        self.collection = collection

    async def get(self, key: str) -> Document | None:
        """Return cached output by key without the internal Mongo ID."""
        document = await self.collection.find_one({"key": key})
        if document is not None:
            document.pop("_id", None)
        return document

    async def put(self, key: str, output: Document, ttl_seconds: int) -> None:
        """Upsert output under ``key`` with an expiry derived from ``ttl_seconds``."""
        narration = cast(Document, output["output"])
        await self.collection.update_one(
            {"key": key},
            {
                "$set": {
                    "key": key,
                    "output": narration,
                    "mode": output.get("mode", "fallback"),
                    "reason_code": output.get("reason_code"),
                    "ttl_seconds": ttl_seconds,
                    "expires_at": _mongo._expiry(ttl_seconds),
                }
            },
            upsert=True,
        )
