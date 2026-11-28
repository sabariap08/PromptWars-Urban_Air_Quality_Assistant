"""Health and provider/database status (booleans and ages only)."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends

from app.api.deps import Services, get_config, get_services
from app.core.config import Settings
from app.schemas.api import HealthOut, StatusOut

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthOut)
async def health() -> HealthOut:
    """Return a minimal liveness response with the API version."""
    return HealthOut(status="ok", version="1.0.0")


@router.get("/status", response_model=StatusOut)
async def status(
    services: Services = Depends(get_services), config: Settings = Depends(get_config)
) -> StatusOut:
    """Return provider, database, and AI configuration status without secrets."""
    last = services.air.last_fetched_at
    age = (datetime.now(UTC) - last).total_seconds() / 60 if last else None
    return StatusOut(
        app_env=config.app_env,
        database="mongodb" if config.mongo_enabled else "memory",
        ai="groq" if config.ai_enabled else "fallback",
        air_provider="open-meteo" if not services.air.last_provider_error else "degraded",
        last_forecast_age_minutes=round(age, 1) if age is not None else None,
        demo_mode=config.app_env == "demo",
    )
