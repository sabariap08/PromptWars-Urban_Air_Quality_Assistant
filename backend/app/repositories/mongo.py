"""MongoDB Atlas repositories with idempotent indexes and TTL expiry."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from pymongo import AsyncMongoClient
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.asynchronous.database import AsyncDatabase

Document = dict[str, Any]

SNAPSHOT_TTL_SECONDS = 7200
PLAN_TTL_SECONDS = 7200
PLEDGE_TTL_SECONDS = 30 * 86400
DAY_SECONDS = 86400


def utc_now() -> datetime:
    return datetime.now(UTC)


def _zoned(moment: datetime) -> datetime:
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)


def _expiry(ttl_seconds: int) -> datetime:
    return utc_now() + timedelta(seconds=ttl_seconds)


def _as_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return _zoned(value)
    try:
        return _zoned(datetime.fromisoformat(str(value)))
    except (TypeError, ValueError):
        return None


def _iso(value: Any) -> Any:
    return value.isoformat() if isinstance(value, datetime) else value


class MongoHouseholds:
    def __init__(self, collection: AsyncCollection[Document]) -> None:
        self.collection = collection

    async def create(self, household: Document) -> Document:
        document: Document = {"_id": household["id"], **household}
        document["last_seen_at"] = _as_datetime(document.get("last_seen_at")) or utc_now()
        await self.collection.insert_one(document)
        return household

    async def get(self, household_id: str) -> Document | None:
        document = await self.collection.find_one({"_id": household_id})
        if document is None:
            return None
        document.pop("_id", None)
        document["last_seen_at"] = _iso(document.get("last_seen_at"))
        return document

    async def update(self, household_id: str, patch: Document) -> Document | None:
        changes: Document = dict(patch)
        if "last_seen_at" in changes:
            changes["last_seen_at"] = _as_datetime(changes["last_seen_at"]) or utc_now()
        await self.collection.update_one({"_id": household_id}, {"$set": changes})
        return await self.get(household_id)

    async def touch_last_seen(self, household_id: str, at: datetime | None = None) -> bool:
        moment = _zoned(at) if at is not None else utc_now()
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


class MongoSnapshots:
    def __init__(self, collection: AsyncCollection[Document]) -> None:
        self.collection = collection

    async def get(self, key: str) -> Document | None:
        document = await self.collection.find_one({"key": key})
        if document is not None:
            document.pop("_id", None)
            document["expires_at"] = _iso(document.get("expires_at"))
        return document

    async def put(self, snapshot: Document) -> None:
        document: Document = {**snapshot}
        document["expires_at"] = _as_datetime(snapshot.get("expires_at")) or _expiry(
            SNAPSHOT_TTL_SECONDS
        )
        await self.collection.update_one({"key": snapshot["key"]}, {"$set": document}, upsert=True)


class MongoPlans:
    def __init__(self, collection: AsyncCollection[Document]) -> None:
        self.collection = collection

    async def put(self, plan: Document) -> None:
        document: Document = {"_id": plan["id"], **plan, "expires_at": _expiry(PLAN_TTL_SECONDS)}
        await self.collection.insert_one(document)

    async def list_for_household(
        self, household_id: str, limit: int = 10, offset: int = 0
    ) -> list[Document]:
        cursor = (
            self.collection.find({"household_id": household_id})
            .sort("generated_at", -1)
            .skip(offset)
            .limit(limit)
        )
        documents = await cursor.to_list(length=limit)
        for document in documents:
            document.pop("_id", None)
            document["expires_at"] = _iso(document.get("expires_at"))
        return documents


class MongoPledges:
    def __init__(self, collection: AsyncCollection[Document]) -> None:
        self.collection = collection

    async def add(self, pledge: Document) -> bool:
        document: Document = {
            "_id": pledge["pledge_id"],
            **pledge,
            "expires_at": _expiry(PLEDGE_TTL_SECONDS),
        }
        try:
            await self.collection.insert_one(document)
        except Exception as exc:
            if "E11000" in str(exc):
                return False
            raise
        return True

    async def aggregate(self, community_code: str, week: str) -> dict[str, int]:
        pipeline: list[Document] = [
            {"$match": {"community_code": community_code, "iso_week": week}},
            {"$group": {"_id": "$action_id", "count": {"$addToSet": "$household_ref"}}},
            {"$project": {"_id": 1, "count": {"$size": "$count"}}},
        ]
        cursor = await self.collection.aggregate(pipeline)
        rows = await cursor.to_list(length=100)
        return {str(row["_id"]): int(row["count"]) for row in rows}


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
                    "expires_at": _expiry(ttl_seconds),
                }
            },
            upsert=True,
        )


class MongoRepositories:
    def __init__(self, uri: str, db_name: str) -> None:
        self.client: AsyncMongoClient[Document] = AsyncMongoClient(
            uri, serverSelectionTimeoutMS=5000
        )
        self.database: AsyncDatabase[Document] = self.client[db_name]
        self.households = MongoHouseholds(self.database["households"])
        self.snapshots = MongoSnapshots(self.database["air_snapshots"])
        self.plans = MongoPlans(self.database["plans"])
        self.pledges = MongoPledges(self.database["pledges"])
        self.narrations = MongoNarrations(self.database["narration_cache"])

    async def create_indexes(self) -> None:
        await self.households.collection.create_index(
            "last_seen_at", expireAfterSeconds=180 * DAY_SECONDS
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
