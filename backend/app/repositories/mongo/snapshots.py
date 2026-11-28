"""Mongo air-snapshot cache repository."""

from __future__ import annotations

from pymongo.asynchronous.collection import AsyncCollection

from app.repositories import mongo as _mongo

from .documents import Document


class MongoSnapshots:
    """Mongo-backed cache for validated forecast snapshots."""

    def __init__(self, collection: AsyncCollection[Document]) -> None:
        """Use a Mongo collection for snapshot documents."""
        self.collection = collection

    async def get(self, key: str) -> Document | None:
        """Return a snapshot by key without its Mongo ID and with an ISO expiry."""
        document = await self.collection.find_one({"key": key})
        if document is not None:
            document.pop("_id", None)
            document["expires_at"] = _mongo._iso(document.get("expires_at"))
        return document

    async def put(self, snapshot: Document) -> None:
        """Upsert a snapshot using its key and a TTL expiry when absent."""
        document: Document = {**snapshot}
        stored = _mongo._as_datetime(snapshot.get("expires_at"))
        document["expires_at"] = stored or _mongo._expiry(_mongo.SNAPSHOT_TTL_SECONDS)
        await self.collection.update_one({"key": snapshot["key"]}, {"$set": document}, upsert=True)
