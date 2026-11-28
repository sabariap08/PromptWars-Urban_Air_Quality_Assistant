"""Mongo plan repository."""

from __future__ import annotations

from pymongo.asynchronous.collection import AsyncCollection

from app.repositories import mongo as _mongo

from .documents import Document


class MongoPlans:
    """Mongo-backed store for generated household plans."""

    def __init__(self, collection: AsyncCollection[Document]) -> None:
        """Use a Mongo collection for plan documents."""
        self.collection = collection

    async def put(self, plan: Document) -> None:
        """Insert a plan with a TTL expiry keyed by the plan ID."""
        expires_at = _mongo._expiry(_mongo.PLAN_TTL_SECONDS)
        document: Document = {"_id": plan["id"], **plan, "expires_at": expires_at}
        await self.collection.insert_one(document)

    async def list_for_household(
        self, household_id: str, limit: int = 10, offset: int = 0
    ) -> list[Document]:
        """Return paged household plans newest first, with ISO expiry timestamps."""
        cursor = (
            self.collection.find({"household_id": household_id})
            .sort("generated_at", -1)
            .skip(offset)
            .limit(limit)
        )
        documents = await cursor.to_list(length=limit)
        for document in documents:
            document.pop("_id", None)
            document["expires_at"] = _mongo._iso(document.get("expires_at"))
        return documents
