"""Repository interfaces. All persistence is behind these protocols."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Protocol


class HouseholdRepository(Protocol):
    async def create(self, household: dict[str, Any]) -> dict[str, Any]: ...

    async def get(self, household_id: str) -> dict[str, Any] | None: ...

    async def update(self, household_id: str, patch: dict[str, Any]) -> dict[str, Any] | None: ...

    async def touch_last_seen(self, household_id: str, at: datetime | None = None) -> bool: ...


class SnapshotRepository(Protocol):
    async def get(self, key: str) -> dict[str, Any] | None: ...

    async def put(self, snapshot: dict[str, Any]) -> None: ...


class PlanRepository(Protocol):
    async def put(self, plan: dict[str, Any]) -> None: ...

    async def list_for_household(
        self, household_id: str, limit: int = 10, offset: int = 0
    ) -> list[dict[str, Any]]: ...


class PledgeRepository(Protocol):
    async def add(self, pledge: dict[str, Any]) -> bool: ...

    async def aggregate(self, community_code: str, week: str) -> dict[str, int]: ...


class NarrationRepository(Protocol):
    async def get(self, key: str) -> dict[str, Any] | None: ...

    async def put(self, key: str, output: dict[str, Any], ttl_seconds: int) -> None: ...


class Repositories(Protocol):
    households: HouseholdRepository
    snapshots: SnapshotRepository
    plans: PlanRepository
    pledges: PledgeRepository
    narrations: NarrationRepository

    async def create_indexes(self) -> None: ...
