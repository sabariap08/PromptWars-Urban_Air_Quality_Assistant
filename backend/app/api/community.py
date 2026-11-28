"""Community pledge and privacy-threshold aggregate routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Response

from app.api.deps import Services, get_services, require_auth
from app.schemas.api import PledgeOut, PledgeRequest

router = APIRouter(tags=["community"])


@router.get("/community/{code}/summary", response_model=dict[str, object])
async def summary(code: str, services: Services = Depends(get_services)) -> dict[str, object]:
    """Return the k-anonymous community summary for a community code.

    Args:
        code: Community identifier whose pledges are aggregated.
        services: Injected service container.

    Returns:
        A JSON-safe summary that hides counts below the anonymity threshold.

    """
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
    """Record a pseudonymous pledge and return the resulting community summary.

    Args:
        household_id: Authenticated household identifier.
        payload: Community code and action identifier to pledge.
        response: Response whose status is set to 200 when the pledge already existed.
        authorization: Bearer token header used for household authentication.
        services: Injected service container.

    Returns:
        Whether the pledge was newly recorded plus the updated summary.

    Raises:
        ApiError: If authentication fails or the action is unknown.

    """
    await require_auth(household_id, services, authorization)
    recorded, result = await services.community.pledge(
        household_id, payload.community_code, payload.action_id
    )
    if not recorded:
        response.status_code = 200
    return PledgeOut(recorded=recorded, summary=result)
