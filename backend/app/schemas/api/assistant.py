"""Assistant question and indoor-audit schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from app.domain.models import IndoorFix, VentWindow
from app.schemas.api.common import StrictModel, valid_timezone
from app.schemas.api.household import Housing


class AskRequest(StrictModel):
    question: str = Field(min_length=1, max_length=300)


class AskOut(StrictModel):
    answer: str
    evidence_ids: list[str]
    needs_clarification: bool
    mode: Literal["ai", "fallback", "refusal"]


class IndoorAuditRequest(StrictModel):
    housing: Housing
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    timezone: str | None = None

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str | None) -> str | None:
        return valid_timezone(value)


class IndoorAuditOut(StrictModel):
    fixes: list[IndoorFix]
    ventilation: VentWindow | None
    note: str = "No indoor AQI is measured or claimed."
    timezone: str = "Asia/Kolkata"
    timezone_defaulted: bool = True
    timezone_abbreviation: str = ""
