"""Plan, simulator and grounded assistant routes."""

from __future__ import annotations

import asyncio
from typing import cast

from fastapi import APIRouter, Depends, Header

from app.api.deps import Services, get_config, get_services, require_auth
from app.core.config import Settings
from app.core.errors import ApiError
from app.core.rate_limit import enforce_llm_limit
from app.schemas.api import AskOut, AskRequest, PlanOut, PlanRequest, SimulateOut, SimulateRequest
from app.services.llm.contracts import AnalysisBundle
from app.services.plan import build_bundle

router = APIRouter(prefix="/households", tags=["planning"])


async def _latest_bundle(
    services: Services, household: dict[str, object], household_id: str
) -> AnalysisBundle:
    """Build an analysis bundle from a household's newest plan and fresh forecast."""
    plans = await services.repositories.plans.list_for_household(household_id, limit=1)
    if not plans:
        raise ApiError(409, "NO_PLAN", "Generate a plan before asking a question")
    location = cast(dict[str, object], household["location"])
    forecast = await services.air.get_forecast(
        cast(float, location["lat"]),
        cast(float, location["lon"]),
        timezone=cast(str | None, location.get("timezone")),
    )
    recommendations = cast(list[dict[str, object]], plans[0]["recommendations"])
    return build_bundle(household, forecast, recommendations, "")


@router.post("/{household_id}/plan", response_model=PlanOut)
async def create_plan(
    household_id: str,
    payload: PlanRequest,
    authorization: str | None = Header(default=None),
    services: Services = Depends(get_services),
    config: Settings = Depends(get_config),
    _limit: None = Depends(enforce_llm_limit),
) -> PlanOut:
    """Create and persist a plan within the configured time budget.

    Raises:
        ApiError: If authentication fails, the budget expires, or the LLM limit is exceeded.

    """
    await require_auth(household_id, services, authorization)
    try:
        async with asyncio.timeout(config.plan_time_budget_seconds):
            plan = await services.plans.create_plan(household_id, payload.user_note)
    except TimeoutError as exc:
        raise ApiError(
            504, "PLAN_TIME_BUDGET_EXCEEDED", "Plan generation took too long. Please try again."
        ) from exc
    return PlanOut.model_validate(plan)


@router.post("/{household_id}/simulate", response_model=SimulateOut)
async def simulate(
    household_id: str,
    payload: SimulateRequest,
    authorization: str | None = Header(default=None),
    services: Services = Depends(get_services),
) -> SimulateOut:
    """Compare two commute options for an authenticated household.

    Raises:
        ApiError: If authentication fails, the household or routine is missing.

    """
    await require_auth(household_id, services, authorization)
    result = await services.simulator.simulate(
        household_id,
        payload.routine_id,
        payload.option_a,
        payload.option_b,
        payload.distance_km,
    )
    return SimulateOut.model_validate(result)


@router.post("/{household_id}/ask", response_model=AskOut)
async def ask(
    household_id: str,
    payload: AskRequest,
    authorization: str | None = Header(default=None),
    services: Services = Depends(get_services),
    _limit: None = Depends(enforce_llm_limit),
) -> AskOut:
    """Answer a grounded follow-up using the household's latest plan.

    Raises:
        ApiError: If authentication fails, no plan exists, or the LLM rate limit is exceeded.

    """
    household = await require_auth(household_id, services, authorization)
    bundle = await _latest_bundle(services, household, household_id)
    answer, mode = await services.assistant.ask(payload.question, bundle)
    return AskOut(
        answer=answer.answer,
        evidence_ids=answer.evidence_ids,
        needs_clarification=answer.needs_clarification,
        mode=mode,
    )
