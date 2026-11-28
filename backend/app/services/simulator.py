"""Counterfactual comparison of two options for one trip."""

from __future__ import annotations

from datetime import datetime
from typing import cast
from zoneinfo import ZoneInfo

from app.core.errors import ApiError
from app.domain.commute import compare_commutes, trip_pm_mean
from app.domain.exposure import relative_change
from app.domain.models import ModeResult
from app.domain.time_windows import as_utc, resolve_timezone
from app.domain.validation import parse_timestamp
from app.repositories.interfaces import Repositories
from app.services.air_quality import AirQualityService
from app.services.data_store import emission_factors, exposure_assumptions
from app.services.plan import hours_from_payload


def _routine(household: dict[str, object], routine_id: str) -> dict[str, object]:
    """Return the requested routine or raise a not-found API error."""
    routines = cast(list[dict[str, object]], household["routines"])
    routine = next((item for item in routines if item["id"] == routine_id), None)
    if routine is None:
        raise ApiError(404, "NOT_FOUND", "Routine not found")
    return routine


async def _household_routine(
    repositories: Repositories, household_id: str, routine_id: str
) -> tuple[dict[str, object], dict[str, object]]:
    """Return a household and its requested routine or raise a not-found error."""
    household = await repositories.households.get(household_id)
    if household is None:
        raise ApiError(404, "NOT_FOUND", "Household not found")
    return household, _routine(household, routine_id)


def _reference(forecast: dict[str, object], now: datetime | None) -> datetime | None:
    """Return the UTC trip reference instant when one can be determined."""
    return as_utc(now) if now is not None else parse_timestamp(forecast["fetched_at"])


async def _trip_pm(
    air: AirQualityService,
    household: dict[str, object],
    routine: dict[str, object],
    now: datetime | None,
) -> tuple[float, ZoneInfo, bool]:
    """Fetch a forecast and compute mean PM2.5 for one routine trip."""
    location = cast(dict[str, object], household["location"])
    zone, defaulted, _ = resolve_timezone(cast(str | None, location.get("timezone")))
    forecast = await air.get_forecast(
        cast(float, location["lat"]), cast(float, location["lon"]), timezone=zone.key, now=now
    )
    hours = hours_from_payload(forecast)
    reference = _reference(forecast, now)
    pm = trip_pm_mean(hours, routine, reference, zone) if reference is not None else 0.0
    return pm, zone, defaulted


def _difference(first: ModeResult, second: ModeResult) -> dict[str, object]:
    """Compare two modeled mode results and return signed differences."""
    change = relative_change(first.exposure, second.exposure)
    return {
        "exposure_low_change": change.low,
        "exposure_high_change": change.high,
        "time_min_change": round(second.time_min - first.time_min, 2),
        "co2e_low_change_g": round(second.co2e_g.low - first.co2e_g.low, 2),
        "co2e_high_change_g": round(second.co2e_g.high - first.co2e_g.high, 2),
    }


def _result(
    household_id: str,
    routine_id: str,
    results: list[ModeResult],
    difference: dict[str, object],
    zone: ZoneInfo,
    defaulted: bool,
) -> dict[str, object]:
    """Assemble the simulator response with assumptions and limitations."""
    return {
        "household_id": household_id,
        "routine_id": routine_id,
        "modes": [item.model_dump(mode="json") for item in results],
        "difference": difference,
        "assumptions": [emission_factors()["source"], exposure_assumptions()["label"]],
        "limitations": [
            "Illustrative ranges, not a measurement or safety rating.",
            "Forecasts are modeled and can be wrong.",
            "Same distance and occupancy assumed for both options.",
        ],
        "timezone": zone.key,
        "timezone_defaulted": defaulted,
    }


class SimulatorService:
    """Compare two commute options against the same forecast trip window."""

    def __init__(self, repositories: Repositories, air: AirQualityService) -> None:
        """Create a simulator service with repositories and forecast access."""
        self.repositories = repositories
        self.air = air

    async def simulate(
        self,
        household_id: str,
        routine_id: str,
        option_a: str,
        option_b: str,
        distance_km: float,
        now: datetime | None = None,
    ) -> dict[str, object]:
        """Compare two modes for a household routine and return ranges with limitations.

        Raises:
            ApiError: If the household or routine is not found.

        """
        household, routine = await _household_routine(self.repositories, household_id, routine_id)
        pm, zone, defaulted = await _trip_pm(self.air, household, routine, now)
        results = compare_commutes(
            distance_km,
            [option_a, option_b],
            pm,
            exposure_assumptions(),
            emission_factors(),
        )
        first, second = results
        return _result(
            household_id, routine_id, results, _difference(first, second), zone, defaulted
        )
