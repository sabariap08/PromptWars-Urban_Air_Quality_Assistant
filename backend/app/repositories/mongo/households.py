"""Mongo household repository."""

from __future__ import annotations

from datetime import datetime, timedelta

from pymongo.asynchronous.collection import AsyncCollection

from app.repositories import mongo as _mongo

from .documents import Document


class MongoHouseholds:
    """Mongo-backed household repository with daily last-seen updates."""

    def __init__(self, collection: AsyncCollection[Document]) -> None:
        """Use a Mongo collection for household documents."""
        self.collection = collection

    async def create(self, household: Document) -> Document:
        """Insert a household keyed by its ID and return the original record."""
        document: Document = {"_id": household["id"], **household}
        stored = _mongo._as_datetime(document.get("last_seen_at"))
        document["last_seen_at"] = stored or _mongo.utc_now()
        await self.collection.insert_one(document)
        return household

    async def get(self, household_id: str) -> Document | None:
        """Return a household without its internal Mongo ID, or None when absent."""
        document = await self.collection.find_one({"_id": household_id})
        if document is None:
            return None
        document.pop("_id", None)
        document["last_seen_at"] = _mongo._iso(document.get("last_seen_at"))
        return document

    async def update(self, household_id: str, patch: Document) -> Document | None:
        """Patch a household and return the refreshed document, or None when absent."""
        changes: Document = dict(patch)
        if "last_seen_at" in changes:
            changes["last_seen_at"] = (
                _mongo._as_datetime(changes["last_seen_at"]) or _mongo.utc_now()
            )
        await self.collection.update_one({"_id": household_id}, {"$set": changes})
        return await self.get(household_id)

    async def touch_last_seen(self, household_id: str, at: datetime | None = None) -> bool:
        """Update last-seen at most once daily and return whether a write occurred."""
        moment = _mongo._zoned(at) if at is not None else _mongo.utc_now()
        cutoff = moment - timedelta(days=1)
        result = await self.collection.update_one(
            {
                "_id": household_id,
                "$or": [
                    {"last_seen_at": {"$lt": cutoff}},
                    {"last_seen_at": {"$exists": False}},
                ],
            },
            {"$set": {"last_seen_at": moment}},
        )
        return bool(getattr(result, "modified_count", 0))
