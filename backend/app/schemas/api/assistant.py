"""Assistant question and indoor-audit schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from app.domain.models import IndoorFix, VentWindow
from app.schemas.api.common import StrictModel, valid_timezone
from app.schemas.api.household import Housing


class AskRequest(StrictModel):
    """Validate a bounded follow-up question from the client."""

    question: str = Field(min_length=1, max_length=300)


class AskOut(StrictModel):
    """Serialize a grounded answer with evidence IDs and its generation mode."""

    answer: str
    evidence_ids: list[str]
    needs_clarification: bool
    mode: Literal["ai", "fallback", "refusal"]


class IndoorAuditRequest(StrictModel):
    """Validate indoor audit housing, coordinates, and optional timezone."""

    housing: Housing
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    timezone: str | None = None

    @field_validator("timezone")
    @classmethod
    def check_timezone(_cls, value: str | None) -> str | None:
        """Validate an optional timezone field for indoor audits.

        Args:
            _cls: Validator owner class supplied by Pydantic.
            value: Optional IANA timezone name.

        Returns:
            The validated timezone, or None when omitted.

        Raises:
            ValueError: If the timezone name is not a recognized IANA zone.

        """
        return valid_timezone(value)


class IndoorAuditOut(StrictModel):
    """Serialize indoor fixes and heuristic ventilation with timezone labels."""

    fixes: list[IndoorFix]
    ventilation: VentWindow | None
    note: str = "No indoor AQI is measured or claimed."
    timezone: str = "Asia/Kolkata"
    timezone_defaulted: bool = True
    timezone_abbreviation: str = ""
