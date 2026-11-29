"""Mongo pledge repository."""

from __future__ import annotations

from typing import cast

from pymongo.asynchronous.collection import AsyncCollection

from app.domain.records import PledgeRecord
from app.repositories import mongo as _mongo

from .documents import Document


class MongoPledges:
    """Mongo-backed store for pseudonymous weekly pledges."""

    def __init__(self, collection: AsyncCollection[Document]) -> None:
        """Use a Mongo collection for pledge documents."""
        self.collection = collection

    async def add(self, pledge: PledgeRecord) -> bool:
        """Insert a pledge with TTL and return False on a duplicate-key conflict."""
        document: Document = {
            "_id": pledge["pledge_id"],
            **pledge,
            "expires_at": _mongo._expiry(_mongo.PLEDGE_TTL_SECONDS),
        }
        try:
            await self.collection.insert_one(document)
        except Exception as exc:
            if "E11000" in str(exc):
                return False
            raise
        return True

    async def aggregate(self, community_code: str, week: str) -> dict[str, int]:
        """Count distinct household references per action for a community and week."""
        pipeline: list[Document] = [
            {"$match": {"community_code": community_code, "iso_week": week}},
            {"$group": {"_id": "$action_id", "count": {"$addToSet": "$household_ref"}}},
            {"$project": {"_id": 1, "count": {"$size": "$count"}}},
        ]
        cursor = await self.collection.aggregate(pipeline)
        rows = await cursor.to_list(length=100)
        return {str(row["_id"]): int(cast(int, row["count"])) for row in rows}
