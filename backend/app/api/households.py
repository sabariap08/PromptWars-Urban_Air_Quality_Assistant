"""Household creation, retrieval and replacement with one-time bearer tokens."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import cast

from fastapi import APIRouter, Depends, Header

from app.api.deps import Services, get_services, require_auth
from app.core.errors import ApiError
from app.core.security import hash_token, new_token, safe_round_coordinate
from app.domain.time_windows import resolve_timezone
from app.schemas.api import HouseholdCreate, HouseholdOut

router = APIRouter(prefix="/households", tags=["households"])
UPDATE_FAILED = "household update failed"


def now() -> str:
    """Return the current UTC instant as an ISO 8601 string."""
    return datetime.now(UTC).isoformat()


def location_dict(payload: HouseholdCreate) -> dict[str, object]:
    """Convert household location input into a rounded, timezone-resolved record."""
    zone, defaulted, _ = resolve_timezone(payload.location.timezone)
    return {
        "display_name": payload.location.display_name,
        "lat": safe_round_coordinate(payload.location.lat),
        "lon": safe_round_coordinate(payload.location.lon),
        "timezone": zone.key,
        "timezone_defaulted": defaulted,
    }


def as_out(household: dict[str, object], token: str | None = None) -> HouseholdOut:
    """Convert a stored household into its public response model.

    The token hash is omitted and the token is included only when newly issued.
    """
    visible = {key: value for key, value in household.items() if key != "token_hash"}
    location = cast(dict[str, object], visible.get("location", {}))
    visible["timezone_defaulted"] = bool(location.get("timezone_defaulted", False))
    return HouseholdOut(token=token, **visible)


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
    household: dict[str, object] = {
        "id": str(uuid.uuid4()),
        "token_hash": hash_token(token),
        "location": location_dict(payload),
        "members": [member.model_dump() for member in payload.members],
        "routines": [routine.model_dump() for routine in payload.routines],
        "housing": payload.housing.model_dump(),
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
    updated: dict[str, object] = {
        "location": location_dict(payload),
        "members": [member.model_dump() for member in payload.members],
        "routines": [routine.model_dump() for routine in payload.routines],
        "housing": payload.housing.model_dump(),
        "community_code": payload.community_code,
        "updated_at": now(),
    }
    result = await services.repositories.households.update(household_id, updated)
    if result is None:
        raise ApiError(409, "UPDATE_FAILED", UPDATE_FAILED)
    return as_out(result)
