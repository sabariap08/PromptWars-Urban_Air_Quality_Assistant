"""Deterministic household profile parsing route."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import Services, get_services
from app.schemas.api import ProfileParseOut, ProfileParseRequest

router = APIRouter(prefix="/profile", tags=["profile"])


@router.post("/parse", response_model=ProfileParseOut)
async def parse_profile(
    payload: ProfileParseRequest, services: Services = Depends(get_services)
) -> ProfileParseOut:
    """Parse free-text household answers without model calls or stored state."""
    result = services.profile.parse(
        payload.members, payload.routines, payload.housing, payload.location
    )
    return ProfileParseOut.model_validate(result)
