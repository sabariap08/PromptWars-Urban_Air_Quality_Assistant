"""Indoor source audit service combining questionnaire rules with the ventilation heuristic."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.domain.indoor import audit_indoor, window_scheduler
from app.domain.time_windows import abbreviation, as_utc, resolve_timezone
from app.domain.validation import parse_timestamp
from app.repositories.interfaces import Repositories
from app.services.air_quality import AirQualityService
from app.services.data_store import breakpoints, indoor_rules
from app.services.plan import hours_from_payload


class IndoorService:
    def __init__(self, repositories: Repositories, air: AirQualityService) -> None:
        self.repositories = repositories
        self.air = air

    async def audit(
        self,
        housing: dict[str, Any],
        lat: float,
        lon: float,
        timezone: str | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        fixes = audit_indoor(housing, indoor_rules())
        zone, defaulted, _ = resolve_timezone(timezone)
        forecast = await self.air.get_forecast(lat, lon, timezone=zone.key, now=now)
        hours = hours_from_payload(forecast)
        reference = as_utc(now) if now is not None else parse_timestamp(forecast["fetched_at"])
        window = window_scheduler(hours, breakpoints(), now=reference, timezone=zone)
        return {
            "fixes": [fix.model_dump(mode="json") for fix in fixes],
            "ventilation": window.model_dump(mode="json") if window else None,
            "note": "No indoor AQI is measured or claimed.",
            "timezone": zone.key,
            "timezone_defaulted": defaulted,
            "timezone_abbreviation": abbreviation(reference or datetime.now(zone), zone),
        }
