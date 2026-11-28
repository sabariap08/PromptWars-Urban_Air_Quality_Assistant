"""Service container and bearer-token authorization helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, cast

import httpx
from fastapi import Header, Request

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.security import verify_token
from app.repositories.in_memory import MemoryRepositories
from app.repositories.interfaces import Repositories
from app.repositories.mongo import MongoRepositories
from app.services.air_quality import AirQualityService
from app.services.assistant import AssistantService
from app.services.community import CommunityService
from app.services.indoor import IndoorService
from app.services.llm.groq_client import GroqLLMClient, LLMClient
from app.services.llm.narrator import NarrationService
from app.services.plan import PlanService
from app.services.simulator import SimulatorService


@dataclass
class Services:
    """Hold the service objects and HTTP clients shared by request handlers."""

    repositories: Repositories
    air: AirQualityService
    plans: PlanService
    narrator: NarrationService
    assistant: AssistantService
    indoor: IndoorService
    simulator: SimulatorService
    community: CommunityService
    http_client: httpx.AsyncClient
    mongo_client: MongoRepositories | None = None


def create_services(config: Settings) -> Services:
    """Build the service container for one application lifespan.

    Args:
        config: Runtime settings selecting Mongo or memory repositories and the LLM client.

    Returns:
        Fully wired services, including an optional Mongo client for startup/shutdown.

    Raises:
        RuntimeError: Propagated only if the Groq client fails outside its handled path.

    """
    repositories = cast(Repositories, MemoryRepositories())
    mongo: MongoRepositories | None = None
    if config.mongo_enabled and config.mongodb_uri:
        mongo = MongoRepositories(config.mongodb_uri, config.mongodb_db)
        repositories = cast(Repositories, mongo)
    http_client = httpx.AsyncClient()
    air = AirQualityService(repositories, config, http_client)
    client: LLMClient | None = None
    if config.ai_enabled:
        try:
            client = GroqLLMClient(config)
        except RuntimeError:
            client = None
    narrator = NarrationService(repositories.narrations, config, client)
    return Services(
        repositories=repositories,
        air=air,
        plans=PlanService(repositories, config, air, narrator),
        narrator=narrator,
        assistant=AssistantService(config, client),
        indoor=IndoorService(repositories, air),
        simulator=SimulatorService(repositories, air),
        community=CommunityService(repositories, config),
        http_client=http_client,
        mongo_client=mongo,
    )


def get_services(request: Request) -> Services:
    """Return services stored on the FastAPI application state."""
    return cast(Services, request.app.state.services)


def get_config(request: Request) -> Settings:
    """Return runtime settings stored on the FastAPI application state."""
    return cast(Settings, request.app.state.config)


async def require_auth(
    household_id: str,
    services: Services,
    authorization: Annotated[str | None, Header()] = None,
) -> dict[str, object]:
    """Verify a bearer token and return the matching household record.

    Args:
        household_id: Household identifier from the route path.
        services: Injected service container.
        authorization: Header expected to contain a bearer token.

    Returns:
        The household record after updating its last-seen timestamp.

    Raises:
        ApiError: If the header is missing, malformed, or the token does not match.

    """
    if not authorization or not authorization.startswith("Bearer "):
        raise ApiError(401, "UNAUTHORIZED", "A bearer token is required")
    token = authorization.removeprefix("Bearer ").strip()
    household = await services.repositories.households.get(household_id)
    if household is None or not verify_token(token, cast(str, household["token_hash"])):
        raise ApiError(401, "UNAUTHORIZED", "Invalid token")
    await services.repositories.households.touch_last_seen(household_id)
    return household
