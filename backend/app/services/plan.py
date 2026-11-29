"""Orchestrates forecast, household, deterministic engine and narration into a plan."""

from __future__ import annotations

from datetime import datetime
from typing import cast

from app.core.config import Settings
from app.core.errors import ApiError
from app.domain.indoor import audit_indoor, window_scheduler
from app.domain.recommendations import RecommendationInputs, build_recommendations
from app.domain.records import HouseholdRecord, PlanRecord, RecommendationRecord
from app.domain.time_windows import resolve_timezone
from app.repositories.interfaces import Repositories
from app.services.air_quality import AirQualityService
from app.services.data_store import breakpoints, indoor_rules
from app.services.llm.narrator import NarrationService
from app.services.plan_assembly import build_commutes, build_plan_record
from app.services.plan_bundle import build_bundle, build_record_inputs
from app.services.plan_context import (
    ForecastContext,
    PlanAnalysis,
    PlanBuild,
    PreparedHousehold,
    build_forecast_context,
    hours_from_payload,
    mean_pm,
    select_decisions,
)

__all__ = ["PlanService", "build_bundle", "hours_from_payload", "mean_pm"]


class PlanService:
    """Orchestrate forecast, planning, impact, narration and persistence."""

    def __init__(
        self,
        repositories: Repositories,
        config: Settings,
        air: AirQualityService,
        narrator: NarrationService,
    ) -> None:
        """Create a plan service with repositories, settings, forecast and narrator."""
        self.repositories = repositories
        self.config = config
        self.air = air
        self.narrator = narrator

    async def create_plan(
        self, household_id: str, user_note: str = "", now: datetime | None = None
    ) -> PlanRecord:
        """Build, narrate, persist and return a plan for a household."""
        household = await self.repositories.households.get(household_id)
        if household is None:
            raise ApiError(404, "NOT_FOUND", "Household not found")
        location = household["location"]
        timezone_name = location.get("timezone") or "Asia/Kolkata"
        zone, defaulted, warning = resolve_timezone(timezone_name)
        prepared = PreparedHousehold(location, timezone_name, zone, defaulted, warning)
        context = await build_forecast_context(
            self.air, prepared, self.config.min_completeness, now
        )
        analysis = self._analysis(household, prepared, context)
        build = PlanBuild(household_id, household, prepared, context, analysis)
        bundle = build_bundle(household, context.forecast, analysis.recommendations, user_note)
        narration, mode, reason = await self.narrator.narrate(bundle)
        inputs = build_record_inputs(self, build, narration, mode, reason)
        plan = build_plan_record(inputs)
        await self.repositories.plans.put(plan)
        return plan

    def _analysis(
        self,
        household: HouseholdRecord,
        prepared: PreparedHousehold,
        context: ForecastContext,
    ) -> PlanAnalysis:
        """Run deterministic planning and build JSON-safe recommendations."""
        decisions = select_decisions(household, prepared, context, self.config.min_improvement)
        fixes = audit_indoor(household["housing"], indoor_rules())
        commutes = build_commutes(household, context.hours, context.reference, prepared.zone)
        window = window_scheduler(
            context.hours, breakpoints(), now=context.reference, timezone=prepared.zone
        )
        recommendation_inputs = RecommendationInputs(
            decisions,
            fixes,
            commutes,
            window,
            context.forecast["fetched_at"],
            household["community_code"],
            self.config.k_anonymity_threshold,
            context.low_confidence,
        )
        recommendations = build_recommendations(recommendation_inputs)
        records = cast(
            list[RecommendationRecord],
            [item.model_dump(mode="json") for item in recommendations],
        )
        return PlanAnalysis(decisions, commutes, records)
