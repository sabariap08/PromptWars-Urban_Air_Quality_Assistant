"""Household intake and storage schemas."""

from __future__ import annotations

from pydantic import Field, field_validator, model_validator

from app.domain._profile_values import (
    MAX_DISTANCE_KM,
    MAX_DURATION_MIN,
    MAX_MEMBERS,
    MAX_ROUTINES_PER_MEMBER,
    MAX_ROUTINES_TOTAL,
    MIN_DISTANCE_KM,
    MIN_DURATION_MIN,
)
from app.domain.records import HouseholdLocation, HousingRecord, MemberRecord, RoutineRecord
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

TIME_ERROR = "use HH:MM"
COMMUNITY_CODE_ERROR = "community code must be 4-24 letters, numbers, _ or -"
UNKNOWN_MEMBER_ERROR = "routine references an unknown member"
ROUTINE_LIMIT_ERROR = "at most 8 routines per member"


class Member(StrictModel):
    """Validate a household member identifier, age band, and sensitivity flag."""

    id: str = Field(min_length=1, max_length=40)
    age_band: AGE_BANDS
    sensitive: bool = False


class Routine(StrictModel):
    """Validate a flexible routine's activity, timing, mode, and distance."""

    id: str = Field(min_length=1, max_length=40)
    member_id: str = Field(min_length=1, max_length=40)
    activity: ACTIVITIES
    duration_min: int = Field(ge=MIN_DURATION_MIN, le=MAX_DURATION_MIN)
    usual_start: str
    window_start: str
    window_end: str
    mode: MODES
    distance_km: float = Field(ge=MIN_DISTANCE_KM, le=MAX_DISTANCE_KM)
    flexible: bool = True

    @field_validator("usual_start", "window_start", "window_end")
    @classmethod
    def check_time(_cls, value: str) -> str:
        """Validate that a routine time uses ``HH:MM``.

        Args:
            _cls: Validator owner class supplied by Pydantic.
            value: Clock string to check.

        Returns:
            The unchanged clock string.

        Raises:
            ValueError: If the value is not a 24-hour ``HH:MM`` string.

        """
        if not TIME_PATTERN.fullmatch(value):
            raise ValueError(TIME_ERROR)
        return value


class Housing(StrictModel):
    """Validate housing and source questionnaire answers."""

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
    """Validate a location's display name, coordinates, and optional timezone."""

    display_name: str = Field(min_length=1, max_length=120)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    timezone: str | None = None

    @field_validator("timezone")
    @classmethod
    def check_timezone(_cls, value: str | None) -> str | None:
        """Validate the optional location timezone.

        Args:
            _cls: Validator owner class supplied by Pydantic.
            value: Optional IANA timezone name.

        Returns:
            The validated timezone, or None when omitted.

        Raises:
            ValueError: If the timezone name is not a recognized IANA zone.

        """
        return valid_timezone(value)


class HouseholdCreate(StrictModel):
    """Validate household intake with members, routines, housing, and code."""

    location: Location
    members: list[Member] = Field(min_length=1, max_length=MAX_MEMBERS)
    routines: list[Routine] = Field(default_factory=list, max_length=MAX_ROUTINES_TOTAL)
    housing: Housing
    community_code: str | None = Field(default=None, max_length=24)

    @field_validator("community_code")
    @classmethod
    def check_code(_cls, value: str | None) -> str | None:
        """Validate an optional community code format.

        Args:
            _cls: Validator owner class supplied by Pydantic.
            value: Optional community code.

        Returns:
            The unchanged code, or None when omitted.

        Raises:
            ValueError: If the code is not 4-24 letters, digits, underscores, or hyphens.

        """
        if value is not None and not COMMUNITY_CODE.fullmatch(value):
            raise ValueError(COMMUNITY_CODE_ERROR)
        return value

    @model_validator(mode="after")
    def routines_per_member(self) -> HouseholdCreate:
        """Validate that routines reference members and respect per-member limits.

        Args:
            self: Household model being validated.

        Returns:
            The validated household model.

        Raises:
            ValueError: If a routine references an unknown member or exceeds eight routines.

        """
        counts: dict[str, int] = {}
        ids = {member.id for member in self.members}
        for routine in self.routines:
            if routine.member_id not in ids:
                raise ValueError(UNKNOWN_MEMBER_ERROR)
            counts[routine.member_id] = counts.get(routine.member_id, 0) + 1
        if any(count > MAX_ROUTINES_PER_MEMBER for count in counts.values()):
            raise ValueError(ROUTINE_LIMIT_ERROR)
        return self


class HouseholdOut(StrictModel):
    """Serialize a stored household with timestamps and optional one-time token."""

    id: str
    token: str | None = None
    location: HouseholdLocation
    members: list[MemberRecord]
    routines: list[RoutineRecord]
    housing: HousingRecord
    community_code: str | None = None
    created_at: str
    updated_at: str
    last_seen_at: str = ""
    timezone_defaulted: bool = False


class LocationResult(StrictModel):
    """Serialize one geocoding result returned to clients."""

    id: int
    name: str
    latitude: float
    longitude: float
    country: str | None = None
    admin1: str | None = None
    timezone: str | None = None
