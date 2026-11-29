"""Shared validation primitives and generic status schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from app.domain._profile_values import (
    ACTIVITIES,
    AGE_BANDS,
    COMMUNITY_CODE_PATTERN,
    FUELS,
    HEATING,
    MODES,
    TIME_PATTERN,
    VENTILATION,
)
from app.domain.time_windows import resolve_timezone

COMMUNITY_CODE = COMMUNITY_CODE_PATTERN

__all__ = [
    "ACTIVITIES",
    "AGE_BANDS",
    "COMMUNITY_CODE",
    "FUELS",
    "HEATING",
    "MODES",
    "TIME_PATTERN",
    "VENTILATION",
    "HealthOut",
    "StatusOut",
    "StrictModel",
    "valid_timezone",
]


def valid_timezone(value: str | None) -> str | None:
    """Validate an optional IANA timezone name using the domain resolver.

    Raises:
        ValueError: If a supplied timezone is invalid.

    """
    if value is None:
        return None
    _, _, warning = resolve_timezone(value)
    if warning:
        raise ValueError(warning)
    return value


class StrictModel(BaseModel):
    """Base API model that rejects unknown fields."""

    model_config = ConfigDict(extra="forbid")


class StatusOut(StrictModel):
    """Serialize provider, database, AI, and forecast-age status flags."""

    app_env: str
    database: str
    ai: str
    air_provider: str
    last_forecast_age_minutes: float | None
    demo_mode: bool


class HealthOut(StrictModel):
    """Serialize a liveness status and API version."""

    status: str
    version: str


class HistoryOut(StrictModel):
    """Serialize a paged list of stored plans."""

    plans: list[dict[str, object]]
    total_shown: int
