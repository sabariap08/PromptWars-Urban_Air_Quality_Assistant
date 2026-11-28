"""Request and response schemas with strict field validation."""

from __future__ import annotations as annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.models import (
    AqiResult,
    CommunitySummary,
    ImpactLedger,
    IndoorFix,
    ModeResult,
    Recommendation,
    VentWindow,
)
from app.domain.time_windows import resolve_timezone
from app.schemas.api.air import ForecastOut, HourOut
from app.schemas.api.assistant import AskOut, AskRequest, IndoorAuditOut, IndoorAuditRequest
from app.schemas.api.common import (
    ACTIVITIES,
    AGE_BANDS,
    COMMUNITY_CODE,
    FUELS,
    HEATING,
    MODES,
    TIME_PATTERN,
    VENTILATION,
    HealthOut,
    HistoryOut,
    StatusOut,
    StrictModel,
    valid_timezone,
)
from app.schemas.api.community import CommunityOut, PledgeOut, PledgeRequest
from app.schemas.api.household import (
    HouseholdCreate,
    HouseholdOut,
    Housing,
    Location,
    LocationResult,
    Member,
    Routine,
)
from app.schemas.api.plan import (
    NarrationOut,
    PlanOut,
    PlanRequest,
    SimulateOut,
    SimulateRequest,
)
from app.schemas.api.profile import ProfileParseOut, ProfileParseRequest

__all__ = [
    "ACTIVITIES",
    "AGE_BANDS",
    "COMMUNITY_CODE",
    "FUELS",
    "HEATING",
    "MODES",
    "TIME_PATTERN",
    "VENTILATION",
    "Any",
    "AqiResult",
    "AskOut",
    "AskRequest",
    "BaseModel",
    "CommunityOut",
    "CommunitySummary",
    "ConfigDict",
    "Field",
    "ForecastOut",
    "HealthOut",
    "HistoryOut",
    "HourOut",
    "HouseholdCreate",
    "HouseholdOut",
    "Housing",
    "ImpactLedger",
    "IndoorAuditOut",
    "IndoorAuditRequest",
    "IndoorFix",
    "Literal",
    "Location",
    "LocationResult",
    "Member",
    "ModeResult",
    "NarrationOut",
    "PlanOut",
    "PlanRequest",
    "PledgeOut",
    "PledgeRequest",
    "ProfileParseOut",
    "ProfileParseRequest",
    "Recommendation",
    "Routine",
    "SimulateOut",
    "SimulateRequest",
    "StatusOut",
    "StrictModel",
    "VentWindow",
    "annotations",
    "field_validator",
    "model_validator",
    "re",
    "resolve_timezone",
    "valid_timezone",
]
