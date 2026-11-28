"""Pseudonymous community pledges with k-anonymous aggregate reads."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.security import household_reference
from app.domain.community import visible_counts
from app.domain.models import CommunitySummary
from app.repositories.interfaces import Repositories
from app.services.data_store import community_actions


class CommunityService:
    """Record pseudonymous pledges and expose only k-anonymous summaries."""

    def __init__(self, repositories: Repositories, config: Settings) -> None:
        """Create a community service with repositories and configuration."""
        self.repositories = repositories
        self.config = config

    async def pledge(
        self, household_id: str, community_code: str, action_id: str
    ) -> tuple[bool, CommunitySummary]:
        """Pseudonymize and store a pledge, then return the current summary.

        Raises:
            ApiError: If the action identifier is not an allowed community action.

        """
        actions = cast(list[dict[str, object]], community_actions()["actions"])
        allowed = {action["id"] for action in actions}
        if action_id not in allowed:
            raise ApiError(422, "INVALID_ACTION", "Unknown community action")
        week = datetime.now(UTC).strftime("%G-W%V")
        reference = household_reference(household_id, self.config.community_secret, week)
        pledge_id = f"{community_code}:{week}:{reference}:{action_id}"
        recorded = await self.repositories.pledges.add(
            {
                "pledge_id": pledge_id,
                "community_code": community_code,
                "action_id": action_id,
                "iso_week": week,
                "household_ref": reference,
            }
        )
        return recorded, await self.summary(community_code)

    async def summary(self, code: str) -> CommunitySummary:
        """Return this week's pledge counts after applying the k-anonymity threshold."""
        week = datetime.now(UTC).strftime("%G-W%V")
        counts = await self.repositories.pledges.aggregate(code, week)
        return visible_counts(counts, self.config.k_anonymity_threshold)
