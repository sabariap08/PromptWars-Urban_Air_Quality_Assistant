"""Service container and bearer-token authorization helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, cast

import httpx
from fastapi import Header, Request

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.security import verify_token
from app.domain.records import HouseholdRecord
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
from app.services.profile import ProfileService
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
    profile: ProfileService
    http_client: httpx.AsyncClient
    mongo_client: MongoRepositories | None = None


def _build_repositories(config: Settings) -> tuple[Repositories, MongoRepositories | None]:
    """Choose Mongo or memory repositories for one application lifespan.

    Args:
        config: Runtime settings selecting the repository backend.

    Returns:
        The active repositories and an optional Mongo client to manage at shutdown.

    """
    repositories = cast(Repositories, MemoryRepositories())
    mongo: MongoRepositories | None = None
    if config.mongo_enabled and config.mongodb_uri:
        mongo = MongoRepositories(
            config.mongodb_uri,
            config.mongodb_db,
            server_selection_timeout_ms=config.mongodb_server_selection_timeout_ms,
            connect_timeout_ms=config.mongodb_connect_timeout_ms,
        )
        repositories = cast(Repositories, mongo)
    return repositories, mongo


def _build_llm_client(config: Settings) -> LLMClient | None:
    """Create the Groq client when enabled, tolerating construction failures.

    Args:
        config: Runtime settings controlling AI availability.

    Returns:
        A Groq client, or None when AI is disabled or setup fails.

    """
    if not config.ai_enabled:
        return None
    try:
        return GroqLLMClient(config)
    except RuntimeError:
        return None


def create_services(config: Settings) -> Services:
    """Build the fully wired service container for one application lifespan."""
    repositories, mongo = _build_repositories(config)
    http_client = httpx.AsyncClient()
    air = AirQualityService(repositories, config, http_client)
    client = _build_llm_client(config)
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
        profile=ProfileService(),
        http_client=http_client,
        mongo_client=mongo,
    )


def get_services(request: Request) -> Services:
    """Return services stored on the FastAPI application state."""
    services: Services = request.app.state.services
    return services


def get_config(request: Request) -> Settings:
    """Return runtime settings stored on the FastAPI application state."""
    config: Settings = request.app.state.config
    return config


async def require_auth(
    household_id: str,
    services: Services,
    authorization: Annotated[str | None, Header()] = None,
) -> HouseholdRecord:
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
    if household is None or not verify_token(token, household["token_hash"]):
        raise ApiError(401, "UNAUTHORIZED", "Invalid token")
    await services.repositories.households.touch_last_seen(household_id)
    return household
