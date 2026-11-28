"""Orchestrates forecast, household, deterministic engine and narration into a plan."""

from __future__ import annotations

from datetime import datetime
from typing import cast
from zoneinfo import ZoneInfo

from app.core.config import Settings
from app.core.errors import ApiError
from app.domain.indoor import audit_indoor, window_scheduler
from app.domain.models import CommuteComparison, HourPoint, ImpactLedger, ShiftDecision
from app.domain.recommendations import build_recommendations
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
from app.services.plan_impact import build_impact

__all__ = ["PlanService", "build_bundle", "hours_from_payload", "mean_pm"]

COMMUTE_ACTIVITIES = {"school_commute", "work_commute"}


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
    ) -> dict[str, object]:
        """Build, narrate, persist and return a plan for a household.

        Args:
            household_id: Identifier of the household to plan for.
            user_note: Sanitized text included in the LLM bundle.
            now: Optional reference time for deterministic planning.

        Returns:
            A JSON-safe plan record including recommendations and impact.

        Raises:
            ApiError: If the household does not exist.

        """
        household = await self._household(household_id)
        prepared = self._prepare(household)
        forecast_ctx = await self._forecast(prepared, now)
        analysis = self._analysis(household, prepared, forecast_ctx)
        bundle = build_bundle(household, forecast_ctx.forecast, analysis.recommendations, user_note)
        narration, mode, reason = await self.narrator.narrate(bundle)
        plan = await self._record(
            household_id, household, prepared, forecast_ctx, analysis, narration, mode, reason
        )
        await self.repositories.plans.put(plan)
        return plan

    async def _household(self, household_id: str) -> dict[str, object]:
        """Return a household or raise a not-found API error."""
        household = await self.repositories.households.get(household_id)
        if household is None:
            raise ApiError(404, "NOT_FOUND", "Household not found")
        return household

    def _prepare(self, household: dict[str, object]) -> PreparedHousehold:
        """Resolve the household location and timezone for deterministic planning."""
        location = cast(dict[str, object], household["location"])
        timezone_name = str(location.get("timezone") or "Asia/Kolkata")
        zone, defaulted, warning = resolve_timezone(timezone_name)
        return PreparedHousehold(location, timezone_name, zone, defaulted, warning)

    async def _forecast(self, prepared: PreparedHousehold, now: datetime | None) -> ForecastContext:
        """Fetch and validate forecast data, computing AQI and mean PM2.5."""
        return await build_forecast_context(self.air, prepared, self.config.min_completeness, now)

    def _decisions(
        self,
        household: dict[str, object],
        prepared: PreparedHousehold,
        forecast_ctx: ForecastContext,
    ) -> list[ShiftDecision]:
        """Select routine timing decisions with deterministic domain logic."""
        return select_decisions(household, prepared, forecast_ctx, self.config.min_improvement)

    def _analysis(
        self,
        household: dict[str, object],
        prepared: PreparedHousehold,
        forecast_ctx: ForecastContext,
    ) -> PlanAnalysis:
        """Run deterministic planning and build JSON-safe recommendations."""
        decisions = self._decisions(household, prepared, forecast_ctx)
        fixes = audit_indoor(cast(dict[str, object], household["housing"]), indoor_rules())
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
            cast(str, forecast_ctx.forecast["fetched_at"]),
            cast(str | None, household.get("community_code")),
            self.config.k_anonymity_threshold,
            forecast_ctx.low_confidence,
        )
        return PlanAnalysis(
            decisions, commutes, [item.model_dump(mode="json") for item in recommendations]
        )

    async def _record(
        self,
        household_id: str,
        household: dict[str, object],
        prepared: PreparedHousehold,
        forecast_ctx: ForecastContext,
        analysis: PlanAnalysis,
        narration: NarrationOutput,
        mode: str,
        reason: str | None,
    ) -> dict[str, object]:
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

    @staticmethod
    def _commutes(
        household: dict[str, object], hours: list[HourPoint], now: datetime, zone: ZoneInfo
    ) -> list[CommuteComparison]:
        """Compare commute modes for every commute routine in a household."""
        return build_commutes(household, hours, now, zone)

    @staticmethod
    def _impact(
        decisions: list[ShiftDecision],
        household: dict[str, object],
        pm: float,
        commutes: list[CommuteComparison],
        low_confidence: bool,
    ) -> ImpactLedger:
        """Build the impact ledger for a plan."""
        return build_impact(decisions, household, pm, commutes, low_confidence)
