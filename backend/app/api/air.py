"""Hourly forecast endpoint with provenance, age and confidence fields."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query

from app.api.deps import Services, get_config, get_services
from app.core.config import Settings
from app.core.errors import ApiError
from app.domain.time_windows import resolve_timezone
from app.schemas.api import ForecastOut, HourOut

router = APIRouter(prefix="/air", tags=["air"])


@router.get("/forecast", response_model=ForecastOut)
async def forecast(
    lat: float = Query(ge=-90, le=90),
    lon: float = Query(ge=-180, le=180),
    timezone: str | None = Query(default=None),
    services: Services = Depends(get_services),
    config: Settings = Depends(get_config),
) -> ForecastOut:
    _, _, warning = resolve_timezone(timezone)
    if warning:
        raise ApiError(422, "VALIDATION_ERROR", warning)
    payload = await services.air.get_forecast(lat, lon, timezone=timezone)
    fetched = datetime.fromisoformat(payload["fetched_at"])
    age = (datetime.now(UTC) - fetched).total_seconds() / 60
    low_confidence = (
        payload["completeness"] < config.min_completeness or payload["aqi"]["value"] is None
    )
    data: dict[str, Any] = {
        **payload,
        "stale": age > config.forecast_ttl_seconds / 60,
        "data_age_minutes": round(age, 1),
        "now_label": payload["fetched_at"],
        "low_confidence": low_confidence,
        "hours": [HourOut.model_validate(hour) for hour in payload["hours"]],
    }
    return ForecastOut.model_validate(data)
