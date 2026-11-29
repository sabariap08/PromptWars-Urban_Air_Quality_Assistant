"""Mongo client and repository bundle with idempotent indexes."""

from __future__ import annotations

from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.repositories import mongo as _mongo

from .documents import Document


class MongoRepositories:
    """Own the AsyncMongoClient and its typed repository bundle."""

    def __init__(
        self,
        uri: str,
        db_name: str,
        server_selection_timeout_ms: int = 5000,
        connect_timeout_ms: int = 5000,
    ) -> None:
        """Connect to ``uri`` with bounded timeouts and expose repository collections."""
        self.client: AsyncMongoClient[Document] = AsyncMongoClient(
            uri,
            serverSelectionTimeoutMS=server_selection_timeout_ms,
            connectTimeoutMS=connect_timeout_ms,
        )
        self.database: AsyncDatabase[Document] = self.client[db_name]
        self.households = _mongo.MongoHouseholds(self.database["households"])
        self.snapshots = _mongo.MongoSnapshots(self.database["air_snapshots"])
        self.plans = _mongo.MongoPlans(self.database["plans"])
        self.pledges = _mongo.MongoPledges(self.database["pledges"])
        self.narrations = _mongo.MongoNarrations(self.database["narration_cache"])

    async def create_indexes(self) -> None:
        """Create unique and TTL indexes; repeated calls are idempotent."""
        await self.households.collection.create_index(
            "last_seen_at", expireAfterSeconds=180 * _mongo.DAY_SECONDS
        )
        await self.snapshots.collection.create_index("expires_at", expireAfterSeconds=0)
        await self.snapshots.collection.create_index([("key", 1)], unique=True)
        await self.plans.collection.create_index([("household_id", 1), ("generated_at", -1)])
        await self.plans.collection.create_index("expires_at", expireAfterSeconds=0)
        await self.pledges.collection.create_index(
            [
                ("community_code", 1),
                ("action_id", 1),
                ("household_ref", 1),
                ("iso_week", 1),
            ],
            unique=True,
        )
        await self.pledges.collection.create_index("expires_at", expireAfterSeconds=0)
        await self.narrations.collection.create_index([("key", 1)], unique=True)
        await self.narrations.collection.create_index("expires_at", expireAfterSeconds=0)

    async def close(self) -> None:
        """Close the underlying Mongo client and its connections."""
        await self.client.close()
