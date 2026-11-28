"""Air quality forecast schemas."""

from __future__ import annotations

from pydantic import Field

from app.domain.models import AqiResult
from app.schemas.api.common import StrictModel


class HourOut(StrictModel):
    """Serialize one forecast hour with optional pollutant and weather values."""

    timestamp: str
    pm2_5: float | None = None
    pm10: float | None = None
    nitrogen_dioxide: float | None = None
    sulphur_dioxide: float | None = None
    ozone: float | None = None
    carbon_monoxide: float | None = None
    temperature_2m: float | None = None
    relative_humidity_2m: float | None = None
    wind_speed_10m: float | None = None
    boundary_layer_height: float | None = None
    suspect: list[str] = Field(default_factory=list)


class ForecastOut(StrictModel):
    """Serialize a forecast with provenance, confidence, and hourly values."""

    location: dict[str, object]
    fetched_at: str
    fetched_at_label: str = ""
    now_label: str = ""
    timezone: str = "Asia/Kolkata"
    timezone_defaulted: bool = True
    timezone_abbreviation: str = ""
    provenance: str
    source: str
    completeness: float
    stale: bool
    data_age_minutes: float
    demo: bool
    low_confidence: bool
    aqi: AqiResult
    hours: list[HourOut]
    warnings: list[str] = Field(default_factory=list)
