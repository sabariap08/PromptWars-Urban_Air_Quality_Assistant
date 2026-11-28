"""Mongo client and repository bundle with idempotent indexes."""

from __future__ import annotations

from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.repositories import mongo as _mongo

from .documents import Document


class MongoRepositories:
    def __init__(self, uri: str, db_name: str) -> None:
        self.client: AsyncMongoClient[Document] = AsyncMongoClient(
            uri, serverSelectionTimeoutMS=5000
        )
        self.database: AsyncDatabase[Document] = self.client[db_name]
        self.households = _mongo.MongoHouseholds(self.database["households"])
        self.snapshots = _mongo.MongoSnapshots(self.database["air_snapshots"])
        self.plans = _mongo.MongoPlans(self.database["plans"])
        self.pledges = _mongo.MongoPledges(self.database["pledges"])
        self.narrations = _mongo.MongoNarrations(self.database["narration_cache"])

    async def create_indexes(self) -> None:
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
        await self.client.close()
