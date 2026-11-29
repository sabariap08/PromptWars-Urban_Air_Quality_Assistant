"""Request and response schemas with strict field validation."""

from __future__ import annotations

from app.domain.models import CommunitySummary
from app.schemas.api.air import ForecastOut, HourOut
from app.schemas.api.assistant import AskOut, AskRequest, IndoorAuditOut, IndoorAuditRequest
from app.schemas.api.common import HealthOut, StatusOut
from app.schemas.api.community import CommunityOut, PledgeOut, PledgeRequest
from app.schemas.api.household import HouseholdCreate, HouseholdOut, LocationResult
from app.schemas.api.plan import PlanOut, PlanRequest, SimulateOut, SimulateRequest
from app.schemas.api.profile import ProfileParseOut, ProfileParseRequest

__all__ = [
    "AskOut",
    "AskRequest",
    "CommunityOut",
    "CommunitySummary",
    "ForecastOut",
    "HealthOut",
    "HourOut",
    "HouseholdCreate",
    "HouseholdOut",
    "IndoorAuditOut",
    "IndoorAuditRequest",
    "LocationResult",
    "PlanOut",
    "PlanRequest",
    "PledgeOut",
    "PledgeRequest",
    "ProfileParseOut",
    "ProfileParseRequest",
    "SimulateOut",
    "SimulateRequest",
    "StatusOut",
]
