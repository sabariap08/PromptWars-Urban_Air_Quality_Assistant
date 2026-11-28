"""Repository interfaces. All persistence is behind these protocols."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol


class HouseholdRepository(Protocol):
    """Define persistence operations for household records."""

    async def create(self, household: dict[str, object]) -> dict[str, object]:
        """Store a household and return the stored record."""
        ...

    async def get(self, household_id: str) -> dict[str, object] | None:
        """Return a household by identifier, or None when absent."""
        ...

    async def update(self, household_id: str, patch: dict[str, object]) -> dict[str, object] | None:
        """Apply a patch and return the updated household, or None when absent."""
        ...

    async def touch_last_seen(self, household_id: str, at: datetime | None = None) -> bool:
        """Update the last-seen timestamp at most once a day and report the change."""
        ...


class SnapshotRepository(Protocol):
    """Define persistence operations for forecast snapshots."""

    async def get(self, key: str) -> dict[str, object] | None:
        """Return a snapshot by key, or None when absent or expired."""
        ...

    async def put(self, snapshot: dict[str, object]) -> None:
        """Store or replace a snapshot under its key."""
        ...


class PlanRepository(Protocol):
    """Define persistence operations for generated plans."""

    async def put(self, plan: dict[str, object]) -> None:
        """Store one generated plan."""
        ...

    async def list_for_household(
        self, household_id: str, limit: int = 10, offset: int = 0
    ) -> list[dict[str, object]]:
        """Return paged plans for a household, newest first."""
        ...


class PledgeRepository(Protocol):
    """Define persistence operations for pseudonymous pledges."""

    async def add(self, pledge: dict[str, object]) -> bool:
        """Add a pledge and return False if it already exists."""
        ...

    async def aggregate(self, community_code: str, week: str) -> dict[str, int]:
        """Return distinct contributor counts by action for a community and week."""
        ...


class NarrationRepository(Protocol):
    """Define persistence operations for cached narration output."""

    async def get(self, key: str) -> dict[str, object] | None:
        """Return cached output by key, or None when absent or expired."""
        ...

    async def put(self, key: str, output: dict[str, object], ttl_seconds: int) -> None:
        """Store narration output with a TTL in seconds."""
        ...


class Repositories(Protocol):
    """Bundle all repository interfaces used by services."""

    households: HouseholdRepository
    snapshots: SnapshotRepository
    plans: PlanRepository
    pledges: PledgeRepository
    narrations: NarrationRepository

    async def create_indexes(self) -> None:
        """Create any required database indexes; implementations may be no-ops."""
        ...
