"""Private assembly of plan record inputs from orchestration context."""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.domain.models import ImpactLedger
from app.domain.records import HouseholdRecord
from app.services._plan_types import (
    ForecastContext,
    PlanAnalysis,
    PlanRecordInputs,
    PreparedHousehold,
)
from app.services.llm.contracts import NarrationOutput
from app.services.plan_context import is_stale
from app.services.plan_impact import build_impact

if TYPE_CHECKING:
    from app.services.plan import PlanService


def _impact_for(
    analysis: PlanAnalysis, household: HouseholdRecord, ctx: ForecastContext
) -> ImpactLedger:
    """Compute the impact ledger for a resolved forecast and analysis."""
    return build_impact(
        analysis.decisions,
        household,
        ctx.pm,
        analysis.commutes,
        ctx.low_confidence,
    )


def _record_inputs(
    service: PlanService,
    household_id: str,
    household: HouseholdRecord,
    prepared: PreparedHousehold,
    ctx: ForecastContext,
    analysis: PlanAnalysis,
    narration: NarrationOutput,
    mode: str,
    reason: str | None,
) -> PlanRecordInputs:
    """Build record inputs from a plan service and resolved context."""
    ledger = _impact_for(analysis, household, ctx)
    return PlanRecordInputs(
        household_id,
        household,
        prepared,
        ctx.reference,
        ctx.forecast,
        ctx.aqi,
        analysis,
        narration,
        mode,
        reason,
        ledger,
        ctx.low_confidence,
        is_stale(ctx.forecast, service.config.forecast_ttl_seconds),
        service.air.last_provider_error,
    )
