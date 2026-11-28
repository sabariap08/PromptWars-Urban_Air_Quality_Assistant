"""Household intake and storage schemas."""

from __future__ import annotations

from typing import Any

from pydantic import Field, field_validator, model_validator

from app.schemas.api.common import (
    ACTIVITIES,
    AGE_BANDS,
    COMMUNITY_CODE,
    FUELS,
    HEATING,
    MODES,
    TIME_PATTERN,
    VENTILATION,
    StrictModel,
    valid_timezone,
)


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
