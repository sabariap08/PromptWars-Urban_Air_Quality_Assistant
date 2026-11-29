"""In-memory repositories used by tests and the clearly labeled demo mode."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from app.core.config import settings
from app.domain.records import HouseholdPatch, HouseholdRecord
from app.repositories._memory_stores import (
    DEFAULT_MAX_ENTRIES,
    LRUDict,
    MemoryPlans,
    MemoryPledges,
    MemorySnapshots,
)
from app.repositories.interfaces import Repositories


def utc_now() -> datetime:
    """Return the current UTC instant for in-memory expiry checks."""
    return datetime.now(UTC)


def _moment(value: object) -> datetime:
    parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)


class MemoryHouseholds:
    """In-memory household store used by tests and demo mode."""

    def __init__(self, maxsize: int = DEFAULT_MAX_ENTRIES) -> None:
        """Create a household store bounded by ``maxsize``."""
        self._data = LRUDict[str, HouseholdRecord](maxsize)
        self.maxsize = self._data.maxsize
        self._lock = asyncio.Lock()

    async def create(self, household: HouseholdRecord) -> HouseholdRecord:
        """Store a copy of a household and return that copy."""
        async with self._lock:
            copy = household.copy()
            self._data.set(household["id"], copy)
            return copy.copy()

    async def get(self, household_id: str) -> HouseholdRecord | None:
        """Return a copy of a household, or None when it is absent."""
        value = self._data.get(household_id)
        return value.copy() if value else None

    async def update(self, household_id: str, patch: HouseholdPatch) -> HouseholdRecord | None:
        """Patch a household and return the updated copy, or None when absent."""
        async with self._lock:
            current = self._data.get(household_id)
            if current is None:
                return None
            updated: HouseholdRecord = {**current, **patch}
            self._data.set(household_id, updated)
            return updated.copy()

    async def touch_last_seen(self, household_id: str, at: datetime | None = None) -> bool:
        """Mark a household seen once per day and return whether it changed."""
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


class MemoryNarrations:
    """In-memory narration cache with expiry timestamps."""

    def __init__(self, maxsize: int = DEFAULT_MAX_ENTRIES) -> None:
        """Create a narration cache bounded by ``maxsize`` entries."""
        self._data = LRUDict[str, dict[str, object]](maxsize)
        self.maxsize = self._data.maxsize

    async def get(self, key: str) -> dict[str, object] | None:
        """Return cached narration output, removing and ignoring expired entries."""
        value = self._data.get(key)
        if value is None:
            return None
        if _moment(value["expires_at"]) <= utc_now():
            self._data.pop(key)
            return None
        return dict(value)

    async def put(self, key: str, output: dict[str, object], ttl_seconds: int) -> None:
        """Store narration output with an absolute expiry derived from ``ttl_seconds``."""
        self._data.set(key, {**output, "expires_at": utc_now() + timedelta(seconds=ttl_seconds)})


class MemoryRepositories:
    """Bundle of in-memory implementations for tests and demo mode."""

    def __init__(self, maxsize: int = settings.memory_repo_max_entries) -> None:
        """Create all in-memory repositories with a shared entry limit."""
        self.households = MemoryHouseholds(maxsize)
        self.snapshots = MemorySnapshots(maxsize)
        self.plans = MemoryPlans(maxsize)
        self.pledges = MemoryPledges(maxsize)
        self.narrations = MemoryNarrations(maxsize)

    async def create_indexes(self) -> None:
        """No-op index setup for the memory backend."""
        return None


__all__ = ["MemoryRepositories", "Repositories"]
