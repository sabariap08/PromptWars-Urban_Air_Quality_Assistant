"""Community k-anonymity threshold and duplicate pledge prevention."""

from __future__ import annotations

import pytest

from app.repositories.in_memory import MemoryRepositories
from app.services.community import CommunityService
from tests.settings_factory import make_settings


@pytest.mark.asyncio
async def test_aggregates_hidden_below_threshold() -> None:
    service = CommunityService(
        MemoryRepositories(), make_settings(app_env="demo", k_anonymity_threshold=3)
    )
    summary = await service.summary("Green4U")
    assert summary.visible is False
    assert summary.action_counts == {}
    assert "Not enough" in summary.message


@pytest.mark.asyncio
async def test_duplicate_pledge_not_counted_twice() -> None:
    service = CommunityService(
        MemoryRepositories(), make_settings(app_env="demo", k_anonymity_threshold=2)
    )
    first, _ = await service.pledge("h1", "Green4U", "IN-VENT-001")
    second, _ = await service.pledge("h1", "Green4U", "IN-VENT-001")
    assert first is True and second is False


@pytest.mark.asyncio
async def test_distinct_actions_are_separate_pledges() -> None:
    service = CommunityService(
        MemoryRepositories(), make_settings(app_env="demo", k_anonymity_threshold=2)
    )
    first, _ = await service.pledge("h1", "Green4U", "IN-VENT-001")
    second, _ = await service.pledge("h1", "Green4U", "IN-COOK-001")
    assert first is True and second is True


@pytest.mark.asyncio
async def test_visible_counts_only_when_enough_distinct_contributors() -> None:
    service = CommunityService(
        MemoryRepositories(), make_settings(app_env="demo", k_anonymity_threshold=2)
    )
    for household in ("h1", "h2"):
        await service.pledge(household, "Green4U", "IN-VENT-001")
    summary = await service.summary("Green4U")
    assert summary.visible is True
    assert summary.action_counts == {"IN-VENT-001": 2}
    assert "household_ref" not in summary.model_dump()
