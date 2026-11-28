"""In-memory repositories used by tests and the clearly labeled demo mode."""

from __future__ import annotations

import asyncio
from collections import OrderedDict
from datetime import UTC, datetime, timedelta
from typing import Generic, TypeVar, cast

from app.core.config import settings
from app.repositories.interfaces import Repositories

K = TypeVar("K")
V = TypeVar("V")
DEFAULT_MAX_ENTRIES = 1000


def utc_now() -> datetime:
    return datetime.now(UTC)


def _moment(value: object) -> datetime:
    parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)


class LRUDict(Generic[K, V]):
    def __init__(self, maxsize: int = DEFAULT_MAX_ENTRIES) -> None:
        self.maxsize = max(1, maxsize)
        self._data: OrderedDict[K, V] = OrderedDict()

    def get(self, key: K) -> V | None:
        if key not in self._data:
            return None
        self._data.move_to_end(key)
        return self._data[key]

    def set(self, key: K, value: V) -> None:
        self._data[key] = value
        self._data.move_to_end(key)
        while len(self._data) > self.maxsize:
            self._data.popitem(last=False)

    def pop(self, key: K) -> None:
        self._data.pop(key, None)

    def values(self) -> list[V]:
        return list(self._data.values())

    def __len__(self) -> int:
        return len(self._data)


class MemoryHouseholds:
    def __init__(self, maxsize: int = DEFAULT_MAX_ENTRIES) -> None:
        self._data = LRUDict[str, dict[str, object]](maxsize)
        self.maxsize = self._data.maxsize
        self._lock = asyncio.Lock()

    async def create(self, household: dict[str, object]) -> dict[str, object]:
        async with self._lock:
            self._data.set(cast(str, household["id"]), dict(household))
            return dict(household)

    async def get(self, household_id: str) -> dict[str, object] | None:
        value = self._data.get(household_id)
        return dict(value) if value else None

    async def update(self, household_id: str, patch: dict[str, object]) -> dict[str, object] | None:
        async with self._lock:
            current = self._data.get(household_id)
            if current is None:
                return None
            current.update(patch)
            self._data.set(household_id, current)
            return dict(current)

    async def touch_last_seen(self, household_id: str, at: datetime | None = None) -> bool:
        moment = _moment(at) if at is not None else utc_now()
        cutoff = moment - timedelta(days=1)
        async with self._lock:
            current = self._data.get(household_id)
            if current is None:
                return False
            try:
                seen = _moment(current.get("last_seen_at"))
            except (TypeError, ValueError):
                seen = None
            if seen is not None and seen >= cutoff:
                return False
            current["last_seen_at"] = moment.isoformat()
            self._data.set(household_id, current)
            return True


class MemorySnapshots:
    def __init__(self, maxsize: int = DEFAULT_MAX_ENTRIES) -> None:
        self._data = LRUDict[str, dict[str, object]](maxsize)
        self.maxsize = self._data.maxsize

    async def get(self, key: str) -> dict[str, object] | None:
        value = self._data.get(key)
        return dict(value) if value else None

    async def put(self, snapshot: dict[str, object]) -> None:
        self._data.set(cast(str, snapshot["key"]), dict(snapshot))


class MemoryPlans:
    def __init__(self, maxsize: int = DEFAULT_MAX_ENTRIES) -> None:
        self._data = LRUDict[str, list[dict[str, object]]](maxsize)
        self.maxsize = self._data.maxsize

    async def put(self, plan: dict[str, object]) -> None:
        household_id = cast(str, plan["household_id"])
        plans = self._data.get(household_id)
        if plans is None:
            plans = []
        plans.append(dict(plan))
        self._data.set(household_id, plans[-self.maxsize :])

    async def list_for_household(
        self, household_id: str, limit: int = 10, offset: int = 0
    ) -> list[dict[str, object]]:
        plans = self._data.get(household_id) or []
        ordered = sorted(plans, key=lambda item: cast(str, item["generated_at"]), reverse=True)
        return [dict(plan) for plan in ordered[offset : offset + limit]]


class MemoryPledges:
    def __init__(self, maxsize: int = DEFAULT_MAX_ENTRIES) -> None:
        self._items = LRUDict[tuple[str, str, str, str], dict[str, object]](maxsize)
        self.maxsize = self._items.maxsize
        self._lock = asyncio.Lock()

    async def add(self, pledge: dict[str, object]) -> bool:
        async with self._lock:
            key = (
                cast(str, pledge["community_code"]),
                cast(str, pledge["action_id"]),
                cast(str, pledge["household_ref"]),
                cast(str, pledge["iso_week"]),
            )
            if self._items.get(key) is not None:
                return False
            self._items.set(key, dict(pledge))
            return True

    async def aggregate(self, community_code: str, week: str) -> dict[str, int]:
        counts: dict[str, set[str]] = {}
        for item in self._items.values():
            if item["community_code"] == community_code and item["iso_week"] == week:
                counts.setdefault(cast(str, item["action_id"]), set()).add(
                    cast(str, item["household_ref"])
                )
        return {action: len(refs) for action, refs in counts.items()}


class MemoryNarrations:
    def __init__(self, maxsize: int = DEFAULT_MAX_ENTRIES) -> None:
        self._data = LRUDict[str, dict[str, object]](maxsize)
        self.maxsize = self._data.maxsize

    async def get(self, key: str) -> dict[str, object] | None:
        value = self._data.get(key)
        if value is None:
            return None
        if _moment(value["expires_at"]) <= utc_now():
            self._data.pop(key)
            return None
        return dict(value)

    async def put(self, key: str, output: dict[str, object], ttl_seconds: int) -> None:
        self._data.set(key, {**output, "expires_at": utc_now() + timedelta(seconds=ttl_seconds)})


class MemoryRepositories:
    """Bundle of in-memory implementations for tests and demo mode."""

    def __init__(self, maxsize: int = settings.memory_repo_max_entries) -> None:
        self.households = MemoryHouseholds(maxsize)
        self.snapshots = MemorySnapshots(maxsize)
        self.plans = MemoryPlans(maxsize)
        self.pledges = MemoryPledges(maxsize)
        self.narrations = MemoryNarrations(maxsize)

    async def create_indexes(self) -> None:
        return None


__all__ = ["Repositories", "MemoryRepositories"]
