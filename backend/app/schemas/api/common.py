"""Shared validation primitives and generic status schemas."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.domain.time_windows import resolve_timezone

AGE_BANDS = Literal["child", "teen", "adult", "elderly"]
ACTIVITIES = Literal[
    "outdoor_play", "school_commute", "work_commute", "exercise", "errands", "gardening"
]
MODES = Literal["walk", "cycle", "two_wheeler", "car", "auto_rickshaw", "bus", "metro", "indoor"]
FUELS = Literal["electricity", "lpg", "biomass", "kerosene"]
HEATING = Literal["none", "electric", "lpg", "coal", "charcoal", "wood"]
VENTILATION = Literal["rarely", "sometimes", "often", "always"]
COMMUNITY_CODE = re.compile(r"^[A-Za-z0-9_-]{4,24}$")
TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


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
