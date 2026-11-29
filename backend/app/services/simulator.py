"""Counterfactual comparison of two options for one trip."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.errors import ApiError
from app.domain.commute import CommuteContext, compare_commutes, trip_pm_mean
from app.domain.exposure import relative_change
from app.domain.models import ModeResult
from app.domain.records import HouseholdRecord, RoutineRecord
from app.domain.time_windows import as_utc, resolve_timezone
from app.domain.validation import parse_timestamp
from app.repositories.interfaces import Repositories
from app.services.air_quality import AirQualityService
from app.services.data_store import emission_factors, exposure_assumptions
from app.services.plan import hours_from_payload

LIMITATIONS = [
    "Illustrative ranges, not a measurement or safety rating.",
    "Forecasts are modeled and can be wrong.",
    "Same distance and occupancy assumed for both options.",
]


@dataclass(frozen=True)
class SimulationRequest:
    """Two commute options compared over the same trip distance."""

    option_a: str
    option_b: str
    distance_km: float
    now: datetime | None = None


@dataclass(frozen=True)
class SimulationOutcome:
    """Resolved mode results and timezone context for one simulator response."""

    household_id: str
    routine_id: str
    results: list[ModeResult]
    first: ModeResult
    second: ModeResult
    zone: ZoneInfo
    defaulted: bool


def _routine(household: HouseholdRecord, routine_id: str) -> RoutineRecord:
    """Return the requested routine or raise a not-found API error."""
    routines = household["routines"]
    routine = next((item for item in routines if item["id"] == routine_id), None)
    if routine is None:
        raise ApiError(404, "NOT_FOUND", "Routine not found")
    return routine


async def _household_routine(
    repositories: Repositories, household_id: str, routine_id: str
) -> tuple[HouseholdRecord, RoutineRecord]:
    """Return a household and its requested routine or raise a not-found error."""
    household = await repositories.households.get(household_id)
    if household is None:
        raise ApiError(404, "NOT_FOUND", "Household not found")
    return household, _routine(household, routine_id)


async def _trip_pm(
    air: AirQualityService,
    household: HouseholdRecord,
    routine: RoutineRecord,
    now: datetime | None,
) -> tuple[float, ZoneInfo, bool]:
    """Fetch a forecast and compute mean PM2.5 for one routine trip."""
    location = household["location"]
    zone, defaulted, _ = resolve_timezone(location.get("timezone"))
    forecast = await air.get_forecast(location["lat"], location["lon"], timezone=zone.key, now=now)
    hours = hours_from_payload(forecast)
    reference = as_utc(now) if now is not None else parse_timestamp(forecast["fetched_at"])
    pm = trip_pm_mean(hours, routine, reference, zone) if reference is not None else 0.0
    return pm, zone, defaulted


def _result(outcome: SimulationOutcome) -> dict[str, object]:
    """Assemble the simulator response with assumptions and differences."""
    change = relative_change(outcome.first.exposure, outcome.second.exposure)
    return {
        "household_id": outcome.household_id,
        "routine_id": outcome.routine_id,
        "modes": [item.model_dump(mode="json") for item in outcome.results],
        "difference": {
            "exposure_low_change": change.low,
            "exposure_high_change": change.high,
            "time_min_change": round(outcome.second.time_min - outcome.first.time_min, 2),
            "co2e_low_change_g": round(outcome.second.co2e_g.low - outcome.first.co2e_g.low, 2),
            "co2e_high_change_g": round(outcome.second.co2e_g.high - outcome.first.co2e_g.high, 2),
        },
        "assumptions": [emission_factors()["source"], exposure_assumptions()["label"]],
        "limitations": LIMITATIONS,
        "timezone": outcome.zone.key,
        "timezone_defaulted": outcome.defaulted,
    }


class SimulatorService:
    """Compare two commute options against the same forecast trip window."""

    def __init__(self, repositories: Repositories, air: AirQualityService) -> None:
        """Create a simulator service with repositories and forecast access."""
        self.repositories = repositories
        self.air = air

    async def simulate(
        self, household_id: str, routine_id: str, request: SimulationRequest
    ) -> dict[str, object]:
        """Compare two modes for a household routine and return ranges with limitations."""
        household, routine = await _household_routine(self.repositories, household_id, routine_id)
        pm, zone, defaulted = await _trip_pm(self.air, household, routine, request.now)
        context = CommuteContext(exposure_assumptions(), emission_factors())
        results = compare_commutes(
            request.distance_km, [request.option_a, request.option_b], pm, context
        )
        first, second = results
        outcome = SimulationOutcome(
            household_id, routine_id, results, first, second, zone, defaulted
        )
        return _result(outcome)
