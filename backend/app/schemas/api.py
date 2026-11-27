"""Request and response schemas with strict field validation."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.models import (
    AqiResult,
    CommunitySummary,
    ImpactLedger,
    IndoorFix,
    ModeResult,
    Recommendation,
    VentWindow,
)
from app.domain.time_windows import resolve_timezone

AGE_BANDS = Literal["child", "teen", "adult", "elderly"]
ACTIVITIES = Literal[
    "outdoor_play", "school_commute", "work_commute", "exercise", "errands", "gardening"
]
MODES = Literal["walk", "cycle", "two_wheeler", "car", "auto_rickshaw", "bus", "metro", "indoor"]
FUELS = Literal["electricity", "lpg", "biomass", "kerosene"]
HEATING = Literal["none", "electric", "lpg", "coal", "charcoal", "wood"]
VENTILATION = Literal["rarely", "sometimes", "often", "always"]
COMMUNITY_CODE = re.compile(r"^[A-Za-z0-9_-]{4,24}$")
TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def valid_timezone(value: str | None) -> str | None:
    if value is None:
        return None
    _, _, warning = resolve_timezone(value)
    if warning:
        raise ValueError(warning)
    return value


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Member(StrictModel):
    id: str = Field(min_length=1, max_length=40)
    age_band: AGE_BANDS
    sensitive: bool = False


class Routine(StrictModel):
    id: str = Field(min_length=1, max_length=40)
    member_id: str = Field(min_length=1, max_length=40)
    activity: ACTIVITIES
    duration_min: int = Field(ge=5, le=240)
    usual_start: str
    window_start: str
    window_end: str
    mode: MODES
    distance_km: float = Field(ge=0, le=200)
    flexible: bool = True

    @field_validator("usual_start", "window_start", "window_end")
    @classmethod
    def check_time(cls, value: str) -> str:
        if not TIME_PATTERN.fullmatch(value):
            raise ValueError("use HH:MM")
        return value


class Housing(StrictModel):
    ventilation: VENTILATION
    gaps: bool
    cooking_fuel: FUELS
    cooking_exhaust: bool
    incense_or_coils: bool
    dry_sweeping: bool
    heating_type: HEATING
    purifier: bool
    indoor_smoking: bool


class Location(StrictModel):
    display_name: str = Field(min_length=1, max_length=120)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    timezone: str | None = None

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str | None) -> str | None:
        return valid_timezone(value)


class HouseholdCreate(StrictModel):
    location: Location
    members: list[Member] = Field(min_length=1, max_length=8)
    routines: list[Routine] = Field(default_factory=list, max_length=32)
    housing: Housing
    community_code: str | None = Field(default=None, max_length=24)

    @field_validator("community_code")
    @classmethod
    def check_code(cls, value: str | None) -> str | None:
        if value is not None and not COMMUNITY_CODE.fullmatch(value):
            raise ValueError("community code must be 4-24 letters, numbers, _ or -")
        return value

    @model_validator(mode="after")
    def routines_per_member(self) -> HouseholdCreate:
        counts: dict[str, int] = {}
        ids = {member.id for member in self.members}
        for routine in self.routines:
            if routine.member_id not in ids:
                raise ValueError("routine references an unknown member")
            counts[routine.member_id] = counts.get(routine.member_id, 0) + 1
        if any(count > 8 for count in counts.values()):
            raise ValueError("at most 8 routines per member")
        return self


class HouseholdOut(StrictModel):
    id: str
    token: str | None = None
    location: dict[str, Any]
    members: list[dict[str, Any]]
    routines: list[dict[str, Any]]
    housing: dict[str, Any]
    community_code: str | None = None
    created_at: str
    updated_at: str
    last_seen_at: str = ""
    timezone_defaulted: bool = False


class LocationResult(StrictModel):
    id: int
    name: str
    latitude: float
    longitude: float
    country: str | None = None
    admin1: str | None = None
    timezone: str | None = None


class HourOut(StrictModel):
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
    location: dict[str, Any]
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


class NarrationOut(StrictModel):
    summary: str
    items: list[dict[str, Any]]
    caveats: list[str]
    followups: list[str]
    mode: Literal["ai", "fallback"]
    reason_code: str | None = None


class PlanRequest(StrictModel):
    user_note: str = Field(default="", max_length=300)


class PlanOut(StrictModel):
    id: str = ""
    household_id: str
    generated_at: str
    generated_at_label: str = ""
    location: dict[str, Any]
    data_notes: dict[str, Any]
    aqi: AqiResult
    recommendations: list[Recommendation]
    impact: ImpactLedger
    narration: NarrationOut
    status: dict[str, Any]


class SimulateRequest(StrictModel):
    routine_id: str = Field(min_length=1, max_length=40)
    option_a: MODES
    option_b: MODES
    distance_km: float = Field(gt=0, le=200)


class SimulateOut(StrictModel):
    household_id: str
    routine_id: str
    modes: list[ModeResult]
    difference: dict[str, float]
    assumptions: list[str]
    limitations: list[str]
    timezone: str = "Asia/Kolkata"
    timezone_defaulted: bool = True


class AskRequest(StrictModel):
    question: str = Field(min_length=1, max_length=300)


class AskOut(StrictModel):
    answer: str
    evidence_ids: list[str]
    needs_clarification: bool
    mode: Literal["ai", "fallback", "refusal"]


class IndoorAuditRequest(StrictModel):
    housing: Housing
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    timezone: str | None = None

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str | None) -> str | None:
        return valid_timezone(value)


class IndoorAuditOut(StrictModel):
    fixes: list[IndoorFix]
    ventilation: VentWindow | None
    note: str = "No indoor AQI is measured or claimed."
    timezone: str = "Asia/Kolkata"
    timezone_defaulted: bool = True
    timezone_abbreviation: str = ""


class PledgeRequest(StrictModel):
    community_code: str = Field(pattern=r"^[A-Za-z0-9_-]{4,24}$")
    action_id: str = Field(min_length=1, max_length=60)


class PledgeOut(StrictModel):
    recorded: bool
    summary: CommunitySummary


class StatusOut(StrictModel):
    app_env: str
    database: str
    ai: str
    air_provider: str
    last_forecast_age_minutes: float | None
    demo_mode: bool


class HealthOut(StrictModel):
    status: str
    version: str


class HistoryOut(StrictModel):
    plans: list[dict[str, Any]]
    total_shown: int


class CommunityOut(StrictModel):
    summary: CommunitySummary
