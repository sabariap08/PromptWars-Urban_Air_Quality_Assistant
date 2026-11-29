"""Household creation, retrieval and replacement with one-time bearer tokens."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Header

from app.api._housing_fields import housing_record
from app.api.deps import Services, get_services, require_auth
from app.core.errors import ApiError
from app.core.security import hash_token, new_token, safe_round_coordinate
from app.domain.records import (
    HouseholdLocation,
    HouseholdPatch,
    HouseholdRecord,
    HousingRecord,
    MemberRecord,
    RoutineRecord,
)
from app.domain.time_windows import resolve_timezone
from app.schemas.api import HouseholdCreate, HouseholdOut

router = APIRouter(prefix="/households", tags=["households"])
UPDATE_FAILED = "household update failed"


def now() -> str:
    """Return the current UTC instant as an ISO 8601 string."""
    return datetime.now(UTC).isoformat()


def location_dict(payload: HouseholdCreate) -> HouseholdLocation:
    """Convert household location input into a rounded, timezone-resolved record."""
    zone, defaulted, _ = resolve_timezone(payload.location.timezone)
    return {
        "display_name": payload.location.display_name,
        "lat": safe_round_coordinate(payload.location.lat),
        "lon": safe_round_coordinate(payload.location.lon),
        "timezone": zone.key,
        "timezone_defaulted": defaulted,
    }


def _members(payload: HouseholdCreate) -> list[MemberRecord]:
    """Convert validated members into stored records."""
    return [
        {
            "id": member.id,
            "age_band": member.age_band,
            "sensitive": member.sensitive,
        }
        for member in payload.members
    ]


def _routines(payload: HouseholdCreate) -> list[RoutineRecord]:
    """Convert validated routines into stored records."""
    return [
        {
            "id": routine.id,
            "member_id": routine.member_id,
            "activity": routine.activity,
            "duration_min": routine.duration_min,
            "usual_start": routine.usual_start,
            "window_start": routine.window_start,
            "window_end": routine.window_end,
            "mode": routine.mode,
            "distance_km": routine.distance_km,
            "flexible": routine.flexible,
        }
        for routine in payload.routines
    ]


def _housing(payload: HouseholdCreate) -> HousingRecord:
    """Convert validated questionnaire answers into a stored record."""
    return housing_record(payload.housing)


def as_out(household: HouseholdRecord, token: str | None = None) -> HouseholdOut:
    """Convert a stored household into its public response model.

    The token hash is omitted and the token is included only when newly issued.
    """
    return HouseholdOut(
        token=token,
        id=household["id"],
        location=household["location"],
        members=household["members"],
        routines=household["routines"],
        housing=household["housing"],
        community_code=household["community_code"],
        created_at=household["created_at"],
        updated_at=household["updated_at"],
        last_seen_at=household["last_seen_at"],
        timezone_defaulted=household["location"]["timezone_defaulted"],
    )


@router.post("", response_model=HouseholdOut, status_code=201)
async def create_household(
    payload: HouseholdCreate, services: Services = Depends(get_services)
) -> HouseholdOut:
    """Create a household with a one-time bearer token and return it.

    Raises:
        ApiError: If the supplied location timezone is invalid.

    """
    token = new_token()
    timestamp = now()
    household: HouseholdRecord = {
        "id": str(uuid.uuid4()),
        "token_hash": hash_token(token),
        "location": location_dict(payload),
        "members": _members(payload),
        "routines": _routines(payload),
        "housing": _housing(payload),
        "community_code": payload.community_code,
        "created_at": timestamp,
        "updated_at": timestamp,
        "last_seen_at": timestamp,
    }
    await services.repositories.households.create(household)
    return as_out(household, token)


@router.get("/{household_id}", response_model=HouseholdOut, response_model_exclude_none=True)
async def get_household(
    household_id: str,
    authorization: str | None = Header(default=None),
    services: Services = Depends(get_services),
) -> HouseholdOut:
    """Return an authenticated household without exposing its token hash.

    Raises:
        ApiError: If the bearer token is missing or invalid.

    """
    household = await require_auth(household_id, services, authorization)
    return as_out(household)


@router.put("/{household_id}", response_model=HouseholdOut, response_model_exclude_none=True)
async def replace_household(
    household_id: str,
    payload: HouseholdCreate,
    authorization: str | None = Header(default=None),
    services: Services = Depends(get_services),
) -> HouseholdOut:
    """Replace an authenticated household's mutable fields.

    Raises:
        ApiError: If authentication fails or the repository update fails.

    """
    await require_auth(household_id, services, authorization)
    updated: HouseholdPatch = {
        "location": location_dict(payload),
        "members": _members(payload),
        "routines": _routines(payload),
        "housing": _housing(payload),
        "community_code": payload.community_code,
        "updated_at": now(),
    }
    result = await services.repositories.households.update(household_id, updated)
    if result is None:
        raise ApiError(409, "UPDATE_FAILED", UPDATE_FAILED)
    return as_out(result)
