"""Orchestrates forecast, household, deterministic engine and narration into a plan."""

from __future__ import annotations

from datetime import datetime
from typing import cast

from app.core.config import Settings
from app.core.errors import ApiError
from app.domain.indoor import audit_indoor, window_scheduler
from app.domain.recommendations import build_recommendations
from app.domain.records import HouseholdRecord, PlanRecord, RecommendationRecord
from app.domain.time_windows import resolve_timezone
from app.repositories.interfaces import Repositories
from app.services._plan_record import _record_inputs
from app.services._plan_steps import build_forecast_context, select_decisions
from app.services._plan_types import ForecastContext, PlanAnalysis, PreparedHousehold
from app.services.air_quality import AirQualityService
from app.services.data_store import breakpoints, indoor_rules
from app.services.llm.contracts import NarrationOutput
from app.services.llm.narrator import NarrationService
from app.services.plan_assembly import build_commutes, build_plan_record
from app.services.plan_bundle import build_bundle
from app.services.plan_context import hours_from_payload, mean_pm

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
        forecast_ctx = await build_forecast_context(
            self.air, prepared, self.config.min_completeness, now
        )
        analysis = self._analysis(household, prepared, forecast_ctx)
        bundle = build_bundle(household, forecast_ctx.forecast, analysis.recommendations, user_note)
        narration, mode, reason = await self.narrator.narrate(bundle)
        plan = await self._record(
            household_id, household, prepared, forecast_ctx, analysis, narration, mode, reason
        )
        await self.repositories.plans.put(plan)
        return plan

    def _analysis(
        self,
        household: HouseholdRecord,
        prepared: PreparedHousehold,
        forecast_ctx: ForecastContext,
    ) -> PlanAnalysis:
        """Run deterministic planning and build JSON-safe recommendations."""
        decisions = select_decisions(household, prepared, forecast_ctx, self.config.min_improvement)
        fixes = audit_indoor(household["housing"], indoor_rules())
        commutes = build_commutes(
            household, forecast_ctx.hours, forecast_ctx.reference, prepared.zone
        )
        window = window_scheduler(
            forecast_ctx.hours, breakpoints(), now=forecast_ctx.reference, timezone=prepared.zone
        )
        recommendations = build_recommendations(
            decisions,
            fixes,
            commutes,
            window,
            forecast_ctx.forecast["fetched_at"],
            household["community_code"],
            self.config.k_anonymity_threshold,
            forecast_ctx.low_confidence,
        )
        records = cast(
            list[RecommendationRecord],
            [item.model_dump(mode="json") for item in recommendations],
        )
        return PlanAnalysis(decisions, commutes, records)

    async def _record(
        self,
        household_id: str,
        household: HouseholdRecord,
        prepared: PreparedHousehold,
        forecast_ctx: ForecastContext,
        analysis: PlanAnalysis,
        narration: NarrationOutput,
        mode: str,
        reason: str | None,
    ) -> PlanRecord:
        """Build the final plan record from narration and deterministic analysis."""
        return build_plan_record(
            _record_inputs(
                self,
                household_id,
                household,
                prepared,
                forecast_ctx,
                analysis,
                narration,
                mode,
                reason,
            )
        )
