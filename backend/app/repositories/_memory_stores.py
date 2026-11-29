"""Private bounded in-memory stores shared by the demo repository bundle."""

from __future__ import annotations

import asyncio

from app.domain.records import ForecastSnapshot, PlanRecord, PledgeRecord
from app.repositories._memory_lru import DEFAULT_MAX_ENTRIES, LRUDict

__all__ = [
    "DEFAULT_MAX_ENTRIES",
    "LRUDict",
    "MemoryPlans",
    "MemoryPledges",
    "MemorySnapshots",
]


class MemorySnapshots:
    """In-memory store for validated forecast snapshots."""

    def __init__(self, maxsize: int = DEFAULT_MAX_ENTRIES) -> None:
        """Create a snapshot store bounded by ``maxsize``.

        Args:
            maxsize: Maximum number of snapshot entries to retain.

        """
        self._data = LRUDict[str, ForecastSnapshot](maxsize)
        self.maxsize = self._data.maxsize

    async def get(self, key: str) -> ForecastSnapshot | None:
        """Return a copy of the snapshot for ``key``, or None when absent.

        Args:
            key: Snapshot cache key.

        Returns:
            A detached snapshot mapping, or None when no snapshot exists.

        """
        value = self._data.get(key)
        return value.copy() if value else None

    async def put(self, snapshot: ForecastSnapshot) -> None:
        """Store a copy of a forecast snapshot under its ``key`` field.

        Args:
            snapshot: Snapshot mapping containing a string ``key``.

        """
        self._data.set(snapshot["key"], snapshot.copy())


class MemoryPlans:
    """In-memory store of recent plans per household."""

    def __init__(self, maxsize: int = DEFAULT_MAX_ENTRIES) -> None:
        """Create a plan store bounded by ``maxsize`` households.

        Args:
            maxsize: Maximum number of households and plans per household.

        """
        self._data = LRUDict[str, list[PlanRecord]](maxsize)
        self.maxsize = self._data.maxsize

    async def put(self, plan: PlanRecord) -> None:
        """Append a plan and keep only the newest ``maxsize`` entries for its household.

        Args:
            plan: Plan record containing ``household_id`` and ``generated_at``.

        """
        household_id = plan["household_id"]
        plans = self._data.get(household_id)
        if plans is None:
            plans = []
        plans.append(plan.copy())
        self._data.set(household_id, plans[-self.maxsize :])

    async def list_for_household(
        self, household_id: str, limit: int = 10, offset: int = 0
    ) -> list[PlanRecord]:
        """Return newest plans for a household using ``offset`` and ``limit``.

        Args:
            household_id: Household whose plans should be listed.
            limit: Maximum number of plans to return.
            offset: Number of newest plans to skip.

        Returns:
            Detached plan mappings ordered from newest to oldest.

        """
        plans = self._data.get(household_id) or []
        ordered = sorted(plans, key=lambda item: item["generated_at"], reverse=True)
        return [plan.copy() for plan in ordered[offset : offset + limit]]


class MemoryPledges:
    """In-memory store of pseudonymous weekly pledges."""

    def __init__(self, maxsize: int = DEFAULT_MAX_ENTRIES) -> None:
        """Create a pledge store bounded by ``maxsize`` distinct pledges.

        Args:
            maxsize: Maximum number of distinct pledge keys to retain.

        """
        self._items = LRUDict[tuple[str, str, str, str], PledgeRecord](maxsize)
        self.maxsize = self._items.maxsize
        self._lock = asyncio.Lock()

    async def add(self, pledge: PledgeRecord) -> bool:
        """Add a pledge and return False when the same weekly pledge already exists.

        Args:
            pledge: Pledge record with community, action, household reference, and week.

        Returns:
            True when the pledge was newly stored, False when it was a duplicate.

        """
        async with self._lock:
            key = (
                pledge["community_code"],
                pledge["action_id"],
                pledge["household_ref"],
                pledge["iso_week"],
            )
            if self._items.get(key) is not None:
                return False
            self._items.set(key, pledge.copy())
            return True

    async def aggregate(self, community_code: str, week: str) -> dict[str, int]:
        """Return distinct contributor counts per action for a community and week.

        Args:
            community_code: Community code to filter pledges by.
            week: ISO week to filter pledges by.

        Returns:
            Mapping from action identifier to distinct contributor count.

        """
        counts: dict[str, set[str]] = {}
        for item in self._items.values():
            if item["community_code"] == community_code and item["iso_week"] == week:
                counts.setdefault(item["action_id"], set()).add(item["household_ref"])
        return {action: len(refs) for action, refs in counts.items()}
