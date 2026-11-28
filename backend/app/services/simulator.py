"""Counterfactual comparison of two options for one trip."""

from __future__ import annotations

from datetime import datetime
from typing import cast

from app.core.errors import ApiError
from app.domain.commute import compare_commutes, trip_pm_mean
from app.domain.exposure import relative_change
from app.domain.time_windows import as_utc, resolve_timezone
from app.domain.validation import parse_timestamp
from app.repositories.interfaces import Repositories
from app.services.air_quality import AirQualityService
from app.services.data_store import emission_factors, exposure_assumptions
from app.services.plan import hours_from_payload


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
        household = await self.repositories.households.get(household_id)
        if household is None:
            raise ApiError(404, "NOT_FOUND", "Household not found")
        routines = cast(list[dict[str, object]], household["routines"])
        routine = next((item for item in routines if item["id"] == routine_id), None)
        if routine is None:
            raise ApiError(404, "NOT_FOUND", "Routine not found")
        location = cast(dict[str, object], household["location"])
        zone, defaulted, _ = resolve_timezone(cast(str | None, location.get("timezone")))
        forecast = await self.air.get_forecast(
            cast(float, location["lat"]), cast(float, location["lon"]), timezone=zone.key, now=now
        )
        hours = hours_from_payload(forecast)
        reference = as_utc(now) if now is not None else parse_timestamp(forecast["fetched_at"])
        pm = trip_pm_mean(hours, routine, reference, zone) if reference is not None else 0.0
        results = compare_commutes(
            distance_km,
            [option_a, option_b],
            pm,
            exposure_assumptions(),
            emission_factors(),
        )
        first, second = results
        change = relative_change(first.exposure, second.exposure)
        difference = {
            "exposure_low_change": change.low,
            "exposure_high_change": change.high,
            "time_min_change": round(second.time_min - first.time_min, 2),
            "co2e_low_change_g": round(second.co2e_g.low - first.co2e_g.low, 2),
            "co2e_high_change_g": round(second.co2e_g.high - first.co2e_g.high, 2),
        }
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
