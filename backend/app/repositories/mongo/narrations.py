"""Mongo narration cache repository."""

from __future__ import annotations

from pymongo.asynchronous.collection import AsyncCollection

from app.repositories import mongo as _mongo

from .documents import Document


class MongoNarrations:
    def __init__(self, collection: AsyncCollection[Document]) -> None:
        self.collection = collection

    async def get(self, key: str) -> Document | None:
        document = await self.collection.find_one({"key": key})
        if document is not None:
            document.pop("_id", None)
        return document

    async def put(self, key: str, output: Document, ttl_seconds: int) -> None:
        await self.collection.update_one(
            {"key": key},
            {
                "$set": {
                    "key": key,
                    "output": output,
                    "ttl_seconds": ttl_seconds,
                    "expires_at": _mongo._expiry(ttl_seconds),
                }
            },
            upsert=True,
        )
