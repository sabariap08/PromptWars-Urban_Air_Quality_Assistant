"""Community pledge and visibility schemas."""

from __future__ import annotations

from pydantic import Field

from app.domain.models import CommunitySummary
from app.schemas.api.common import StrictModel


class PledgeRequest(StrictModel):
    community_code: str = Field(pattern=r"^[A-Za-z0-9_-]{4,24}$")
    action_id: str = Field(min_length=1, max_length=60)


class PledgeOut(StrictModel):
    recorded: bool
    summary: CommunitySummary


class CommunityOut(StrictModel):
    summary: CommunitySummary
