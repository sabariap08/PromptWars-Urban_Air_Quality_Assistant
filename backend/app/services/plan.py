"""Orchestrates forecast + household + deterministic engine + narration into a plan."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.security import sanitize_text
from app.domain.aqi import compute_cpcb_style_aqi
from app.domain.commute import avoided_co2e, commute_modes, compare_commutes, trip_pm_mean
from app.domain.exposure import ExposureResult, Range, exposure_range
from app.domain.impact import build_ledger
from app.domain.indoor import audit_indoor, window_scheduler
from app.domain.models import CommuteComparison, HourPoint
from app.domain.planner import plan_routines, sensitivity_key
from app.domain.recommendations import build_recommendations
from app.domain.time_windows import (
    abbreviation,
    as_utc,
    format_local,
    local_iso,
    next_occurrence,
    resolve_timezone,
)
from app.domain.validation import parse_timestamp
from app.repositories.interfaces import Repositories
from app.services.air_quality import AirQualityService
from app.services.data_store import (
    breakpoints,
    emission_factors,
    exposure_assumptions,
    indoor_rules,
)
from app.services.llm.contracts import AnalysisBundle, DataNotes, ItemContract
from app.services.llm.narrator import NarrationService

COMMUTE_ACTIVITIES = {"school_commute", "work_commute"}


def hours_from_payload(payload: dict[str, Any]) -> list[HourPoint]:
    points: list[HourPoint] = []
    for hour in payload["hours"]:
        timestamp = parse_timestamp(hour["timestamp"])
        if timestamp is None:
            continue
        values = {key: hour.get(key) for key in hour if key not in {"timestamp", "suspect"}}
        points.append(
            HourPoint(timestamp=timestamp, values=values, suspect=hour.get("suspect", []))
        )
    return points


def mean_pm(hours: list[HourPoint]) -> float:
    values = [point.values.get("pm2_5") for point in hours if point.values.get("pm2_5") is not None]
    return sum(value for value in values if value is not None) / len(values) if values else 0.0


def build_bundle(
    household: dict[str, Any],
    forecast: dict[str, Any],
    recommendations: list[dict[str, Any]],
    user_note: str,
) -> AnalysisBundle:
    aqi = forecast["aqi"]
    items = [
        ItemContract(
            item_id=item["item_id"],
            rule_id=item["evidence"]["rule_id"],
            member_id=item["member_id"],
            action=item["action"],
            facts=item["facts"],
            assumptions=item["assumptions"],
            confidence=item["confidence"],
        )
        for item in recommendations
    ]
    return AnalysisBundle(
        prompt_version="2026-11-27-v1",
        locale="en",
        data_notes=DataNotes(
            provider=forecast["source"],
            provenance=forecast["provenance"],
            fetched_at=forecast["fetched_at"],
            completeness=forecast["completeness"],
            cpcb_style_aqi=aqi["value"],
            category=aqi["category"],
        ),
        household_summary=(
            f"{len(household['members'])} members, {len(household['routines'])} routines, "
            f"location {household['location']['display_name']} "
            f"({household['location'].get('timezone', 'Asia/Kolkata')})"
        ),
        items=items,
        user_note=sanitize_text(user_note),
    )


class PlanService:
    def __init__(
        self,
        repositories: Repositories,
        config: Settings,
        air: AirQualityService,
        narrator: NarrationService,
    ) -> None:
        self.repositories = repositories
        self.config = config
        self.air = air
        self.narrator = narrator

    async def create_plan(
        self, household_id: str, user_note: str = "", now: datetime | None = None
    ) -> dict[str, Any]:
        household = await self.repositories.households.get(household_id)
        if household is None:
            raise ApiError(404, "NOT_FOUND", "Household not found")
        location = household["location"]
        timezone_name = str(location.get("timezone") or "Asia/Kolkata")
        zone, defaulted, timezone_warning = resolve_timezone(timezone_name)
        forecast = await self.air.get_forecast(
            location["lat"], location["lon"], timezone=timezone_name, now=now
        )
        hours = hours_from_payload(forecast)
        reference = self._reference(hours, forecast, now)
        aqi = compute_cpcb_style_aqi(
            hours,
            breakpoints(),
            forecast["completeness"],
            now=reference,
            timezone=timezone_name,
            include_outlook=True,
        )
        pm = mean_pm(hours)
        decisions = plan_routines(
            household["routines"],
            household["members"],
            hours,
            breakpoints(),
            exposure_assumptions(),
            forecast["completeness"],
            self.config.min_improvement,
            now=reference,
            timezone=zone,
        )
        fixes = audit_indoor(household["housing"], indoor_rules())
        commutes = self._commutes(household, hours, reference, zone)
        window = window_scheduler(hours, breakpoints(), now=reference, timezone=zone)
        low_confidence = self._low_confidence(forecast, aqi.value)
        recommendations = build_recommendations(
            decisions,
            fixes,
            commutes,
            window,
            forecast["fetched_at"],
            household.get("community_code"),
            self.config.k_anonymity_threshold,
            low_confidence,
        )
        recommendations_json = [item.model_dump(mode="json") for item in recommendations]
        bundle = build_bundle(household, forecast, recommendations_json, user_note)
        narration, mode, reason = await self.narrator.narrate(bundle)
        ledger = self._impact(decisions, household, pm, commutes, low_confidence)
        generated_at = local_iso(reference, zone)
        plan = {
            "id": f"plan-{household_id}-{generated_at}",
            "household_id": household_id,
            "generated_at": generated_at,
            "generated_at_label": format_local(reference, zone),
            "location": location,
            "data_notes": {
                "provider": forecast["source"],
                "provenance": forecast["provenance"],
                "fetched_at": forecast["fetched_at"],
                "completeness": forecast["completeness"],
                "label": aqi.label,
                "aqi_window_label": aqi.window_label,
                "timezone": zone.key,
                "timezone_defaulted": defaulted,
                "timezone_abbreviation": abbreviation(reference, zone),
                "timezone_warning": timezone_warning,
            },
            "aqi": aqi.model_dump(mode="json"),
            "recommendations": recommendations_json,
            "impact": ledger.model_dump(mode="json"),
            "narration": {
                **narration.model_dump(mode="json"),
                "mode": mode,
                "reason_code": reason,
            },
            "status": {
                "stale": self._stale(forecast),
                "demo_data": forecast["demo"],
                "low_confidence": low_confidence,
                "ai_mode": mode,
                "provider_error": self.air.last_provider_error,
            },
        }
        await self.repositories.plans.put(plan)
        return plan

    @staticmethod
    def _reference(
        hours: list[HourPoint], forecast: dict[str, Any], now: datetime | None
    ) -> datetime:
        if now is not None:
            return as_utc(now)
        fetched = parse_timestamp(forecast["fetched_at"])
        if fetched is not None:
            return fetched
        return hours[-1].timestamp if hours else datetime.now(UTC)

    @staticmethod
    def _commutes(
        household: dict[str, Any], hours: list[HourPoint], now: datetime, zone: ZoneInfo
    ) -> list[CommuteComparison]:
        factors = emission_factors()
        assumptions = exposure_assumptions()
        commutes: list[CommuteComparison] = []
        for routine in household["routines"]:
            if routine.get("activity") not in COMMUTE_ACTIVITIES:
                continue
            current_mode = str(routine["mode"])
            modes = commute_modes(current_mode, factors)
            start = next_occurrence(str(routine["usual_start"]), now, zone)
            trip_pm = trip_pm_mean(hours, routine, now, zone)
            commutes.append(
                CommuteComparison(
                    routine_id=str(routine["id"]),
                    member_id=str(routine["member_id"]),
                    distance_km=float(routine["distance_km"]),
                    current_mode=current_mode,
                    modes=compare_commutes(
                        float(routine["distance_km"]), modes, trip_pm, assumptions, factors
                    ),
                    pm25_mean=trip_pm,
                    time_label=format_local(start, zone),
                )
            )
        return commutes

    def _low_confidence(self, forecast: dict[str, Any], aqi_value: int | None) -> bool:
        return forecast["completeness"] < self.config.min_completeness or aqi_value is None

    def _stale(self, forecast: dict[str, Any]) -> bool:
        fetched = parse_timestamp(forecast["fetched_at"])
        if fetched is None:
            return True
        try:
            age = (datetime.now(UTC) - fetched).total_seconds()
        except (TypeError, ValueError):
            return True
        return age > self.config.forecast_ttl_seconds

    @staticmethod
    def _impact(
        decisions: list[Any],
        household: dict[str, Any],
        pm: float,
        commutes: list[CommuteComparison],
        low_confidence: bool,
    ) -> Any:
        assumptions = exposure_assumptions()
        routines = {str(item["id"]): item for item in household["routines"]}
        members = {str(item["id"]): item for item in household["members"]}
        baseline_low: list[float] = []
        baseline_high: list[float] = []
        planned_low: list[float] = []
        planned_high: list[float] = []
        for decision in decisions:
            routine = routines[decision.routine_id]
            member = members.get(decision.member_id, {"age_band": "adult"})
            duration = float(routine["duration_min"]) / 60
            sensitivity = sensitivity_key(member)
            usual = exposure_range(
                pm, duration, routine["activity"], routine["mode"], assumptions, sensitivity
            )
            planned_mode = "indoor_filtered" if decision.action == "indoor" else routine["mode"]
            plan = exposure_range(
                pm, duration, routine["activity"], planned_mode, assumptions, sensitivity
            )
            baseline_low.append(usual.index.low)
            baseline_high.append(usual.index.high)
            planned_low.append(plan.index.low)
            planned_high.append(plan.index.high)
        baseline = _average_result(baseline_low, baseline_high)
        planned = _average_result(planned_low, planned_high)
        savings = [avoided_co2e(item)[0] for item in commutes]
        avoided = Range(
            low=round(sum(item.low for item in savings), 2),
            high=round(sum(item.high for item in savings), 2),
        )
        return build_ledger(baseline, planned, avoided, low_confidence)


def _average_result(lows: list[float], highs: list[float]) -> ExposureResult:
    average_low = sum(lows) / len(lows) if lows else 100.0
    average_high = sum(highs) / len(highs) if highs else 100.0
    return ExposureResult(
        index=Range(low=round(average_low, 2), high=round(average_high, 2)),
        raw=Range(low=0, high=0),
        factors={},
        sensitivity=1.0,
    )
