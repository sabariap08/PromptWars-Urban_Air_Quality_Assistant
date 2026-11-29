"""Indoor source audit service combining questionnaire rules with the ventilation heuristic."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domain.indoor import audit_indoor, window_scheduler
from app.domain.records import HousingRecord
from app.domain.time_windows import abbreviation, as_utc, resolve_timezone
from app.domain.validation import parse_timestamp
from app.repositories.interfaces import Repositories
from app.services.air_quality import AirQualityService
from app.services.data_store import breakpoints, indoor_rules
from app.services.plan import hours_from_payload


@dataclass(frozen=True)
class IndoorRequest:
    """Location and reference time for one indoor audit."""

    lat: float
    lon: float
    timezone: str | None = None
    now: datetime | None = None


class IndoorService:
    """Audit indoor sources and schedule a labeled ventilation window."""

    def __init__(self, repositories: Repositories, air: AirQualityService) -> None:
        """Create an indoor service with repositories and forecast access."""
        self.repositories = repositories
        self.air = air

    async def audit(self, housing: HousingRecord, request: IndoorRequest) -> dict[str, object]:
        """Return ranked indoor fixes and heuristic ventilation for a location.

        Raises:
            ApiError: Propagated from forecast retrieval when the provider fails in production.

        """
        fixes = audit_indoor(housing, indoor_rules())
        zone, defaulted, _ = resolve_timezone(request.timezone)
        forecast = await self.air.get_forecast(
            request.lat, request.lon, timezone=zone.key, now=request.now
        )
        hours = hours_from_payload(forecast)
        fetched = parse_timestamp(forecast["fetched_at"])
        reference = as_utc(request.now) if request.now is not None else fetched
        window = window_scheduler(hours, breakpoints(), now=reference, timezone=zone)
        return {
            "fixes": [fix.model_dump(mode="json") for fix in fixes],
            "ventilation": window.model_dump(mode="json") if window else None,
            "note": "No indoor AQI is measured or claimed.",
            "timezone": zone.key,
            "timezone_defaulted": defaulted,
            "timezone_abbreviation": abbreviation(reference or datetime.now(zone), zone),
        }
