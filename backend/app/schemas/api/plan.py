"""Plan generation and mode-simulation schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.domain._profile_values import MAX_DISTANCE_KM
from app.domain.models import AqiResult, ImpactLedger, ModeResult, Recommendation
from app.schemas.api.common import MODES, StrictModel


class NarrationOut(StrictModel):
    """Serialize narration output with mode, caveats, and follow-ups."""

    summary: str
    items: list[dict[str, object]]
    caveats: list[str]
    followups: list[str]
    mode: Literal["ai", "fallback"]
    reason_code: str | None = None


class PlanRequest(StrictModel):
    """Validate an optional bounded user note for plan generation."""

    user_note: str = Field(default="", max_length=300)


class PlanOut(StrictModel):
    """Serialize a generated plan with AQI, recommendations, impact, and status."""

    id: str = ""
    household_id: str
    generated_at: str
    generated_at_label: str = ""
    location: dict[str, object]
    data_notes: dict[str, object]
    aqi: AqiResult
    recommendations: list[Recommendation]
    impact: ImpactLedger
    narration: NarrationOut
    status: dict[str, object]


class SimulateRequest(StrictModel):
    """Validate two commute options and the shared trip distance."""

    routine_id: str = Field(min_length=1, max_length=40)
    option_a: MODES
    option_b: MODES
    distance_km: float = Field(gt=0, le=MAX_DISTANCE_KM)


class SimulateOut(StrictModel):
    """Serialize a commute simulation with mode ranges and stated limitations."""

    household_id: str
    routine_id: str
    modes: list[ModeResult]
    difference: dict[str, float]
    assumptions: list[str]
    limitations: list[str]
    timezone: str = "Asia/Kolkata"
    timezone_defaulted: bool = True
