"""Plan generation and mode-simulation schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.domain.models import AqiResult, ImpactLedger, ModeResult, Recommendation
from app.schemas.api.common import MODES, StrictModel


class NarrationOut(StrictModel):
    summary: str
    items: list[dict[str, object]]
    caveats: list[str]
    followups: list[str]
    mode: Literal["ai", "fallback"]
    reason_code: str | None = None


class PlanRequest(StrictModel):
    user_note: str = Field(default="", max_length=300)


class PlanOut(StrictModel):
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
    routine_id: str = Field(min_length=1, max_length=40)
    option_a: MODES
    option_b: MODES
    distance_km: float = Field(gt=0, le=200)


class SimulateOut(StrictModel):
    household_id: str
    routine_id: str
    modes: list[ModeResult]
    difference: dict[str, float]
    assumptions: list[str]
    limitations: list[str]
    timezone: str = "Asia/Kolkata"
    timezone_defaulted: bool = True
