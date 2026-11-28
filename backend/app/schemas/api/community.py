"""Community pledge and visibility schemas."""

from __future__ import annotations

from pydantic import Field

from app.domain.models import CommunitySummary
from app.schemas.api.common import StrictModel


class PledgeRequest(StrictModel):
    """Validate a community code and known-shape action identifier."""

    community_code: str = Field(pattern=r"^[A-Za-z0-9_-]{4,24}$")
    action_id: str = Field(min_length=1, max_length=60)


class PledgeOut(StrictModel):
    """Serialize whether a pledge was recorded and the current summary."""

    recorded: bool
    summary: CommunitySummary


class CommunityOut(StrictModel):
    """Serialize a community summary for API responses."""

    summary: CommunitySummary
