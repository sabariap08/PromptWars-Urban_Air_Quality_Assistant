"""Shared forecast, household and decision context for plan generation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import cast
from zoneinfo import ZoneInfo

from app.domain.aqi import AqiOptions, compute_cpcb_style_aqi
from app.domain.models import AqiResult, CommuteComparison, HourPoint, ShiftDecision
from app.domain.planner import PlanContext, plan_routines
from app.domain.records import (
    ForecastPayload,
    HouseholdLocation,
    HouseholdRecord,
    RecommendationRecord,
)
from app.domain.time_windows import as_utc
from app.domain.validation import parse_timestamp
from app.services.air_quality import AirQualityService
from app.services.data_store import breakpoints, exposure_assumptions


@dataclass(frozen=True)
class PreparedHousehold:
    """Resolved household location and timezone for deterministic planning."""

    location: HouseholdLocation
    timezone_name: str
    zone: ZoneInfo
    defaulted: bool
    warning: str | None


@dataclass(frozen=True)
class ForecastContext:
    """Validated forecast values used by planning and record assembly."""

    forecast: ForecastPayload
    hours: list[HourPoint]
    reference: datetime
    aqi: AqiResult
    pm: float
    low_confidence: bool


@dataclass(frozen=True)
class PlanAnalysis:
    """Deterministic decisions, commutes and recommendations for one plan."""

    decisions: list[ShiftDecision]
    commutes: list[CommuteComparison]
    recommendations: list[RecommendationRecord]


@dataclass(frozen=True)
class PlanBuild:
    """Resolved values that feed narration and final plan record assembly."""

    household_id: str
    household: HouseholdRecord
    prepared: PreparedHousehold
    context: ForecastContext
    analysis: PlanAnalysis


def hours_from_payload(payload: ForecastPayload) -> list[HourPoint]:
    """Parse valid hourly points from a forecast payload."""
    points: list[HourPoint] = []
    for hour in payload["hours"]:
        timestamp = parse_timestamp(hour["timestamp"])
        if timestamp is None:
            continue
        values = {key: hour.get(key) for key in hour if key not in {"timestamp", "suspect"}}
        points.append(
            HourPoint(
                timestamp=timestamp,
                values=values,
                suspect=cast(list[str], hour.get("suspect", [])),
            )
        )
    return points


def mean_pm(hours: list[HourPoint]) -> float:
    """Return mean PM2.5 across available hours, or zero."""
    values = [point.values.get("pm2_5") for point in hours if point.values.get("pm2_5") is not None]
    return sum(value for value in values if value is not None) / len(values) if values else 0.0


def reference_time(
    hours: list[HourPoint], forecast: ForecastPayload, now: datetime | None
) -> datetime:
    """Resolve the UTC instant used for deterministic planning."""
    if now is not None:
        return as_utc(now)
    fetched = parse_timestamp(forecast["fetched_at"])
    if fetched is not None:
        return fetched
    return hours[-1].timestamp if hours else datetime.now(UTC)


def is_low_confidence(
    forecast: ForecastPayload, aqi_value: int | None, min_completeness: float
) -> bool:
    """Check whether completeness or AQI coverage is insufficient."""
    return forecast["completeness"] < min_completeness or aqi_value is None


def is_stale(forecast: ForecastPayload, ttl_seconds: float) -> bool:
    """Check whether a forecast exceeds its freshness window."""
    fetched = parse_timestamp(forecast["fetched_at"])
    if fetched is None:
        return True
    try:
        age = (datetime.now(UTC) - fetched).total_seconds()
    except (TypeError, ValueError):
        return True
    return age > ttl_seconds


def forecast_aqi(
    hours: list[HourPoint],
    forecast: ForecastPayload,
    timezone_name: str,
    reference: datetime,
) -> AqiResult:
    """Compute CPCB-style AQI for plan confidence checks."""
    options = AqiOptions(now=reference, timezone=timezone_name, include_outlook=True)
    return compute_cpcb_style_aqi(hours, breakpoints(), forecast["completeness"], options)


async def build_forecast_context(
    air: AirQualityService,
    prepared: PreparedHousehold,
    min_completeness: float,
    now: datetime | None,
) -> ForecastContext:
    """Fetch and validate forecast data for a prepared household."""
    forecast = await air.get_forecast(
        prepared.location["lat"],
        prepared.location["lon"],
        timezone=prepared.timezone_name,
        now=now,
    )
    hours = hours_from_payload(forecast)
    reference = reference_time(hours, forecast, now)
    aqi = forecast_aqi(hours, forecast, prepared.timezone_name, reference)
    low_confidence = is_low_confidence(forecast, aqi.value, min_completeness)
    return ForecastContext(forecast, hours, reference, aqi, mean_pm(hours), low_confidence)


def select_decisions(
    household: HouseholdRecord,
    prepared: PreparedHousehold,
    context: ForecastContext,
    min_improvement: float,
) -> list[ShiftDecision]:
    """Select routine timing decisions with deterministic domain logic."""
    planning = PlanContext(
        breakpoints(),
        exposure_assumptions(),
        context.forecast["completeness"],
        min_improvement,
        now=context.reference,
        timezone=prepared.zone,
    )
    return plan_routines(household["routines"], household["members"], context.hours, planning)
