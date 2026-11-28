"""Private deterministic planning steps used by the plan service."""

from __future__ import annotations

from datetime import datetime
from typing import cast

from app.domain.aqi import compute_cpcb_style_aqi
from app.domain.models import AqiResult, HourPoint, ShiftDecision
from app.domain.planner import plan_routines
from app.services._plan_types import ForecastContext, PreparedHousehold
from app.services.air_quality import AirQualityService
from app.services.data_store import breakpoints, exposure_assumptions
from app.services.plan_context import (
    hours_from_payload,
    is_low_confidence,
    mean_pm,
    reference_time,
)


def forecast_aqi(
    hours: list[HourPoint],
    forecast: dict[str, object],
    timezone_name: str,
    reference: datetime,
) -> AqiResult:
    """Compute AQI values from forecast hours for plan confidence checks.

    Args:
        hours: Parsed hourly forecast points.
        forecast: Enriched forecast payload containing completeness.
        timezone_name: Timezone used for local AQI labels.
        reference: UTC instant used as the AQI window end.

    Returns:
        CPCB-style AQI result including an outlook when available.

    """
    return compute_cpcb_style_aqi(
        hours,
        breakpoints(),
        cast(float, forecast["completeness"]),
        now=reference,
        timezone=timezone_name,
        include_outlook=True,
    )


async def build_forecast_context(
    air: AirQualityService,
    prepared: PreparedHousehold,
    min_completeness: float,
    now: datetime | None,
) -> ForecastContext:
    """Fetch and validate forecast data for a prepared household.

    Args:
        air: Air-quality service used to fetch forecast payloads.
        prepared: Resolved household location and timezone.
        min_completeness: Minimum acceptable forecast completeness.
        now: Optional reference time for deterministic fetching.

    Returns:
        Context containing the forecast, hours, AQI and confidence flag.

    """
    forecast = await air.get_forecast(
        cast(float, prepared.location["lat"]),
        cast(float, prepared.location["lon"]),
        timezone=prepared.timezone_name,
        now=now,
    )
    hours = hours_from_payload(forecast)
    reference = reference_time(hours, forecast, now)
    aqi = forecast_aqi(hours, forecast, prepared.timezone_name, reference)
    low_confidence = is_low_confidence(forecast, aqi.value, min_completeness)
    return ForecastContext(forecast, hours, reference, aqi, mean_pm(hours), low_confidence)


def select_decisions(
    household: dict[str, object],
    prepared: PreparedHousehold,
    forecast_ctx: ForecastContext,
    min_improvement: float,
) -> list[ShiftDecision]:
    """Select routine timing decisions with deterministic domain logic.

    Args:
        household: Household record containing routines and members.
        prepared: Resolved timezone context for local timing.
        forecast_ctx: Forecast hours and confidence context.
        min_improvement: Minimum exposure improvement required to shift.

    Returns:
        Selected timing decisions for the household routines.

    """
    return plan_routines(
        cast(list[dict[str, object]], household["routines"]),
        cast(list[dict[str, object]], household["members"]),
        forecast_ctx.hours,
        breakpoints(),
        exposure_assumptions(),
        cast(float, forecast_ctx.forecast["completeness"]),
        min_improvement,
        now=forecast_ctx.reference,
        timezone=prepared.zone,
    )
