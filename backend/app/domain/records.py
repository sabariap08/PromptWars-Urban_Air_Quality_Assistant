"""Typed JSON records passed between domain, repository, service, and API layers."""

from __future__ import annotations

from typing import Literal, TypedDict

from app.core.json_types import JsonObject

Confidence = Literal["high", "medium", "low"]


class MemberRecord(TypedDict):
    """Stored household member."""

    id: str
    age_band: str
    sensitive: bool


class RoutineRecord(TypedDict):
    """Stored flexible routine."""

    id: str
    member_id: str
    activity: str
    duration_min: int
    usual_start: str
    window_start: str
    window_end: str
    mode: str
    distance_km: float
    flexible: bool


class HousingRecord(TypedDict):
    """Stored indoor source questionnaire."""

    ventilation: str
    gaps: bool
    cooking_fuel: str
    cooking_exhaust: bool
    incense_or_coils: bool
    dry_sweeping: bool
    heating_type: str
    purifier: bool
    indoor_smoking: bool


class HouseholdLocation(TypedDict):
    """Rounded and timezone-resolved household location."""

    display_name: str
    lat: float
    lon: float
    timezone: str
    timezone_defaulted: bool


class HouseholdRecord(TypedDict):
    """Persisted household with its one-time token hash."""

    id: str
    token_hash: str
    location: HouseholdLocation
    members: list[MemberRecord]
    routines: list[RoutineRecord]
    housing: HousingRecord
    community_code: str | None
    created_at: str
    updated_at: str
    last_seen_at: str


class HouseholdPatch(TypedDict):
    """Mutable household fields written by a replacement request."""

    location: HouseholdLocation
    members: list[MemberRecord]
    routines: list[RoutineRecord]
    housing: HousingRecord
    community_code: str | None
    updated_at: str


class EvidenceRecord(TypedDict):
    """Evidence attached to an exposed recommendation."""

    rule_id: str
    fetched_at: str
    sources: list[str]
    assumptions: list[str]
    provenance: str


class RecommendationRecord(TypedDict):
    """JSON-safe recommendation returned by the planner."""

    item_id: str
    kind: str
    member_id: str | None
    action: str
    facts: JsonObject
    evidence: EvidenceRecord
    assumptions: list[str]
    confidence: Confidence


class ForecastIdentity(TypedDict):
    """Provenance fields shared by forecast payloads."""

    location: dict[str, object]
    fetched_at: str
    fetched_at_label: str
    timezone: str
    timezone_defaulted: bool
    timezone_abbreviation: str
    provenance: str
    source: str


class ForecastPayload(TypedDict):
    """Enriched forecast returned by the air service."""

    location: dict[str, object]
    fetched_at: str
    fetched_at_label: str
    timezone: str
    timezone_defaulted: bool
    timezone_abbreviation: str
    provenance: str
    source: str
    completeness: float
    aqi: JsonObject
    hours: list[JsonObject]
    warnings: list[str]
    demo: bool


class ForecastSnapshot(TypedDict):
    """Persisted forecast cache snapshot."""

    key: str
    provider: str
    fetched_at: str
    provenance: str
    completeness: float
    hours: list[JsonObject]
    expires_at: str
    payload: ForecastPayload


class ParsedRoutine(TypedDict):
    """Routine parsed from free text before validation."""

    id: str
    member_id: str
    activity: str
    duration_min: int | None
    usual_start: str
    window_start: str
    window_end: str
    mode: str
    distance_km: float | None
    flexible: bool | None


class PledgeRecord(TypedDict):
    """Pseudonymous weekly community pledge."""

    pledge_id: str
    community_code: str
    action_id: str
    iso_week: str
    household_ref: str


class PlanRecord(TypedDict):
    """Persisted generated plan."""

    id: str
    household_id: str
    generated_at: str
    generated_at_label: str
    location: HouseholdLocation
    data_notes: JsonObject
    aqi: JsonObject
    recommendations: list[RecommendationRecord]
    impact: JsonObject
    narration: JsonObject
    status: JsonObject
