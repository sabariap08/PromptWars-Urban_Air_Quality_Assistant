"""Private typed values shared by plan assembly and orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from app.domain.aqi import AqiResult
from app.domain.models import CommuteComparison, HourPoint, ImpactLedger, ShiftDecision
from app.domain.records import (
    ForecastPayload,
    HouseholdLocation,
    HouseholdRecord,
    RecommendationRecord,
)
from app.services.llm.contracts import NarrationOutput


@dataclass(frozen=True)
class PreparedHousehold:
    """Resolved household location context used for deterministic planning.

    Args:
        location: Household location mapping.
        timezone_name: Timezone identifier selected for the request.
        zone: Resolved timezone for local labels.
        defaulted: Whether a timezone was substituted for a missing value.
        warning: Optional timezone warning shown to the user.

    """

    location: HouseholdLocation
    timezone_name: str
    zone: ZoneInfo
    defaulted: bool
    warning: str | None


@dataclass(frozen=True)
class ForecastContext:
    """Validated forecast values used to build recommendations.

    Args:
        forecast: Enriched forecast payload.
        hours: Parsed hourly forecast points.
        reference: UTC instant used for deterministic planning.
        aqi: Computed CPCB-style AQI result.
        pm: Mean PM2.5 across available forecast hours.
        low_confidence: Whether forecast confidence is below the minimum.

    """

    forecast: ForecastPayload
    hours: list[HourPoint]
    reference: datetime
    aqi: AqiResult
    pm: float
    low_confidence: bool


@dataclass(frozen=True)
class PlanAnalysis:
    """Deterministic analysis results included in a plan.

    Args:
        decisions: Selected routine timing decisions.
        commutes: Compared commute options for the household.
        recommendations: JSON-safe recommendation records.

    """

    decisions: list[ShiftDecision]
    commutes: list[CommuteComparison]
    recommendations: list[RecommendationRecord]


@dataclass(frozen=True)
class PlanRecordInputs:
    """Resolved values used to assemble one plan record.

    Args:
        household_id: Identifier of the planned household.
        household: Original household record.
        prepared: Resolved location and timezone context.
        reference: UTC instant used for generated timestamps.
        forecast: Enriched forecast payload.
        aqi: Computed AQI result.
        analysis: Deterministic decisions, commutes, and recommendations.
        narration: Validated narration output.
        mode: Narration mode, either ``ai`` or ``fallback``.
        reason: Optional narration fallback reason code.
        ledger: Computed impact ledger.
        low_confidence: Whether the forecast is low confidence.
        stale: Whether the forecast exceeds its TTL.
        provider_error: Last forecast provider error, when any.

    """

    household_id: str
    household: HouseholdRecord
    prepared: PreparedHousehold
    reference: datetime
    forecast: ForecastPayload
    aqi: AqiResult
    analysis: PlanAnalysis
    narration: NarrationOutput
    mode: str
    reason: str | None
    ledger: ImpactLedger
    low_confidence: bool
    stale: bool
    provider_error: str | None
