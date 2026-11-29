"""Profile parser edge cases and deterministic fallback branches."""

from __future__ import annotations

from app.domain._profile_fields import (
    _parse_housing,
    _parse_members,
    _parse_routine_line,
    _parse_routines,
)
from app.domain._profile_location import _parse_location
from app.domain.profile import parse_profile_text


def test_member_parser_deduplicates_and_rejects_unknown_ages() -> None:
    members, warnings = _parse_members("m1 adult\n m1 child\n mx toddler\nm2 elderly sensitive")
    assert [member["id"] for member in members] == ["m1", "m2"]
    assert members[1]["sensitive"] is True
    assert len(warnings) == 2


def test_member_parser_keeps_only_eight_members() -> None:
    text = "\n".join(f"m{index} adult" for index in range(9))
    members, warnings = _parse_members(text)
    assert len(members) == 8
    assert warnings == ["Only the first eight members were kept"]


def test_routine_parser_rejects_unknown_members_and_invalid_values() -> None:
    assert _parse_routine_line("r1 ghost work_commute 60 09:00 07:00 11:00 car 8", {"m1"}) is None
    assert _parse_routine_line("r1 m1 unknown 60 09:00 07:00 11:00 car 8", {"m1"}) is None
    assert _parse_routine_line("r1 m1 work_commute 3 09:00 07:00 11:00 car 8", {"m1"}) is None
    assert _parse_routine_line("r1 m1 work_commute 60 25:00 07:00 11:00 car 8", {"m1"}) is None
    assert _parse_routine_line("r1 m1 work_commute 60 09:00 07:00 11:00 car 300", {"m1"}) is None


def test_routine_parser_preserves_fixed_mode_and_limits_per_member() -> None:
    line = "r1 m1 work_commute 60 09:00 07:00 11:00 car 8 fixed"
    routine = _parse_routine_line(line, {"m1"})
    assert routine is not None
    assert routine["flexible"] is False
    routines, warnings = _parse_routines("\n".join([line] * 9), {"m1"})
    assert len(routines) == 8
    assert warnings == ["Only the first eight routines for m1 were kept"]


def test_housing_parser_reports_every_missing_field() -> None:
    housing, warnings = _parse_housing("ventilation=rarely")
    assert housing == {}
    assert len(warnings) == 8


def test_location_parser_warns_on_invalid_timezone_and_range() -> None:
    location, warnings = _parse_location(
        "display_name=Delhi, lat=28.65, lon=77.23, timezone=Not/AZone"
    )
    assert location is not None
    assert location["timezone"] is None
    assert warnings == ["Timezone was not recognized; defaulted"]
    assert _parse_location("name=Delhi, lat=100, lon=77.23")[0] is None
    assert _parse_location("nowhere")[0] is None


def test_parse_profile_text_falls_back_on_incomplete_housing() -> None:
    result = parse_profile_text("m1 adult", "none", "ventilation=often", "Delhi | 28.65, 77.23")
    assert result.profile is None
    assert result.reason_code == "PARSE_INCOMPLETE"
    assert any("Housing field" in warning for warning in result.warnings)
