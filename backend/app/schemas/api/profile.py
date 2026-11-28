"""Schemas for the deterministic household profile parser."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.schemas.api.common import StrictModel
from app.schemas.api.household import HouseholdCreate


class ProfileParseRequest(StrictModel):
    """Validate the four required free-text profile answers."""

    members: str = Field(min_length=1, max_length=4000)
    routines: str = Field(min_length=1, max_length=4000)
    housing: str = Field(min_length=1, max_length=4000)
    location: str = Field(min_length=1, max_length=4000)


class ProfileParseOut(StrictModel):
    """Serialize a parsed profile or the safe deterministic fallback."""

    mode: Literal["parsed", "fallback"]
    reason_code: str | None = None
    warnings: list[str] = Field(default_factory=list)
    profile: HouseholdCreate
