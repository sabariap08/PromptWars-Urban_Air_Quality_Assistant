"""Community pledge and privacy-threshold aggregate routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Header, Response

from app.api.deps import Services, get_services, require_auth
from app.schemas.api import PledgeOut, PledgeRequest

router = APIRouter(tags=["community"])


@router.get("/community/{code}/summary", response_model=dict[str, Any])
async def summary(code: str, services: Services = Depends(get_services)) -> dict[str, Any]:
    result = await services.community.summary(code)
    return result.model_dump(mode="json")


@router.post("/households/{household_id}/pledges", response_model=PledgeOut)
async def pledge(
    household_id: str,
    payload: PledgeRequest,
    response: Response,
    authorization: str | None = Header(default=None),
    services: Services = Depends(get_services),
) -> PledgeOut:
    await require_auth(household_id, services, authorization)
    recorded, result = await services.community.pledge(
        household_id, payload.community_code, payload.action_id
    )
    if not recorded:
        response.status_code = 200
    return PledgeOut(recorded=recorded, summary=result)
