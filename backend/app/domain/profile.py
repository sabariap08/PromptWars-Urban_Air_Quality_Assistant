"""Deterministic household profile parsing with an explicit fallback path."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain._profile_fields import _parse_housing, _parse_members, _parse_routines
from app.domain._profile_location import _parse_location


@dataclass(frozen=True)
class ProfileParseResult:
    """Carry a parsed profile, warnings, and an optional fallback reason code."""

    profile: dict[str, object] | None
    warnings: list[str]
    reason_code: str | None = None


def parse_profile_text(
    members: str, routines: str, housing: str, location: str
) -> ProfileParseResult:
    """Parse four free-text answers into a household profile or explain fallback."""
    parsed_members, member_warnings = _parse_members(members)
    parsed_housing, housing_warnings = _parse_housing(housing)
    parsed_location, location_warnings = _parse_location(location)
    warnings = [*member_warnings, *housing_warnings, *location_warnings]
    if not parsed_members or not parsed_housing or parsed_location is None:
        return ProfileParseResult(None, warnings, "PARSE_INCOMPLETE")
    member_ids = {str(member["id"]) for member in parsed_members}
    parsed_routines, routine_warnings = _parse_routines(routines, member_ids)
    profile: dict[str, object] = {
        "location": parsed_location,
        "members": parsed_members,
        "routines": parsed_routines,
        "housing": parsed_housing,
    }
    return ProfileParseResult(profile, [*warnings, *routine_warnings])


def fallback_profile() -> dict[str, object]:
    """Return a safe deterministic profile when confident parsing is impossible."""
    return {
        "location": {
            "display_name": "Delhi",
            "lat": 28.65,
            "lon": 77.23,
            "timezone": None,
        },
        "members": [{"id": "m1", "age_band": "adult", "sensitive": False}],
        "routines": [],
        "housing": {
            "ventilation": "sometimes",
            "gaps": False,
            "cooking_fuel": "electricity",
            "cooking_exhaust": True,
            "incense_or_coils": False,
            "dry_sweeping": False,
            "heating_type": "none",
            "purifier": False,
            "indoor_smoking": False,
        },
    }
