"""Deterministic parsing helpers for free-text household profile answers."""

from __future__ import annotations

import re
from typing import cast

from app.domain._profile_common import _mapping, _number

AGE_BANDS = frozenset({"child", "teen", "adult", "elderly"})
ACTIVITIES = frozenset(
    {"outdoor_play", "school_commute", "work_commute", "exercise", "errands", "gardening"}
)
MODES = frozenset(
    {"walk", "cycle", "two_wheeler", "car", "auto_rickshaw", "bus", "metro", "indoor"}
)
FUELS = frozenset({"electricity", "lpg", "biomass", "kerosene"})
HEATING = frozenset({"none", "electric", "lpg", "coal", "charcoal", "wood"})
VENTILATION = frozenset({"rarely", "sometimes", "often", "always"})
TRUE_WORDS = frozenset({"yes", "true", "1", "y", "on"})
FALSE_WORDS = frozenset({"no", "false", "0", "n", "off"})
ITEM_PATTERN = re.compile(r"[\n;]+")
TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
BOOL_FIELDS = (
    "gaps",
    "cooking_exhaust",
    "incense_or_coils",
    "dry_sweeping",
    "purifier",
    "indoor_smoking",
)
ENUM_FIELDS = {"ventilation": VENTILATION, "cooking_fuel": FUELS, "heating_type": HEATING}
MAX_MEMBERS = 8
MAX_ROUTINES_PER_MEMBER = 8
MIN_DISTANCE_KM = 0.0
MAX_DISTANCE_KM = 200.0
MIN_MEMBER_TOKENS = 2
ROUTINE_TOKEN_COUNT = 9
FLEXIBLE_TOKEN_INDEX = 9
MIN_DURATION_MIN = 5
MAX_DURATION_MIN = 240


def _items(text: str) -> list[str]:
    return [item.strip() for item in ITEM_PATTERN.split(text) if item.strip()]


def _integer(value: str) -> int | None:
    parsed = _number(value)
    return int(parsed) if parsed is not None and parsed.is_integer() else None


def _boolean(value: str) -> bool | None:
    normalized = value.strip().lower()
    if normalized in TRUE_WORDS:
        return True
    if normalized in FALSE_WORDS:
        return False
    return None


def _flexible(value: str) -> bool | None:
    normalized = value.strip().lower()
    if normalized in {"flexible", "adjustable"}:
        return True
    if normalized in {"fixed", "inflexible"}:
        return False
    return _boolean(value)


def _is_time(value: str) -> bool:
    return TIME_PATTERN.fullmatch(value) is not None


def _parse_members(text: str) -> tuple[list[dict[str, object]], list[str]]:
    members: list[dict[str, object]] = []
    warnings: list[str] = []
    seen: set[str] = set()
    for raw in _items(text):
        tokens = [token.strip().lower() for token in re.split(r"[,\s=|]+", raw) if token.strip()]
        if len(tokens) < MIN_MEMBER_TOKENS or tokens[0] in seen or tokens[1] not in AGE_BANDS:
            warnings.append(f"Member could not be parsed: {raw}")
            continue
        if len(members) >= MAX_MEMBERS:
            warnings.append("Only the first eight members were kept")
            break
        sensitive = "sensitive" in tokens[2:] and "not" not in tokens[2:]
        members.append({"id": tokens[0], "age_band": tokens[1], "sensitive": sensitive})
        seen.add(tokens[0])
    if not members:
        warnings.append("No household members were parsed")
    return members, warnings


def _parse_routine_line(raw: str, member_ids: set[str]) -> dict[str, object] | None:
    tokens = re.split(r"\s+", raw.strip())
    if len(tokens) < ROUTINE_TOKEN_COUNT:
        return None
    routine_id, member_id, activity, duration_text, usual, start, end, mode, distance_text = tokens[
        :ROUTINE_TOKEN_COUNT
    ]
    flexible = (
        _flexible(tokens[FLEXIBLE_TOKEN_INDEX]) if len(tokens) > FLEXIBLE_TOKEN_INDEX else True
    )
    routine: dict[str, object] = {
        "id": routine_id,
        "member_id": member_id,
        "activity": activity,
        "duration_min": _integer(duration_text),
        "usual_start": usual,
        "window_start": start,
        "window_end": end,
        "mode": mode,
        "distance_km": _number(distance_text),
        "flexible": flexible,
    }
    return routine if _valid_routine(routine, member_ids) else None


def _valid_routine_identity(member_id: str, activity: str, mode: str, member_ids: set[str]) -> bool:
    return member_id in member_ids and activity in ACTIVITIES and mode in MODES


def _valid_routine_numbers(
    flexible: bool | None, duration: int | None, distance: float | None
) -> bool:
    if flexible is None or duration is None or distance is None:
        return False
    return MIN_DURATION_MIN <= duration <= MAX_DURATION_MIN and (
        MIN_DISTANCE_KM <= distance <= MAX_DISTANCE_KM
    )


def _valid_routine_times(usual: str, start: str, end: str) -> bool:
    if not all(_is_time(value) for value in (usual, start, end)):
        return False
    return start <= usual <= end


def _valid_routine(routine: dict[str, object], member_ids: set[str]) -> bool:
    member_id = cast(str, routine["member_id"])
    activity = cast(str, routine["activity"])
    mode = cast(str, routine["mode"])
    flexible = cast(bool | None, routine["flexible"])
    duration = cast(int | None, routine["duration_min"])
    distance = cast(float | None, routine["distance_km"])
    usual = cast(str, routine["usual_start"])
    start = cast(str, routine["window_start"])
    end = cast(str, routine["window_end"])
    return (
        _valid_routine_identity(member_id, activity, mode, member_ids)
        and _valid_routine_numbers(flexible, duration, distance)
        and _valid_routine_times(usual, start, end)
    )


def _parse_routines(text: str, member_ids: set[str]) -> tuple[list[dict[str, object]], list[str]]:
    routines: list[dict[str, object]] = []
    warnings: list[str] = []
    counts: dict[str, int] = {}
    for raw in _items(text):
        routine = _parse_routine_line(raw, member_ids)
        if routine is None:
            warnings.append(f"Routine could not be parsed: {raw}")
            continue
        member_id = str(routine["member_id"])
        count = counts.get(member_id, 0)
        if count >= MAX_ROUTINES_PER_MEMBER:
            warnings.append(f"Only the first eight routines for {member_id} were kept")
            continue
        routines.append(routine)
        counts[member_id] = count + 1
    return routines, warnings


def _parse_housing(text: str) -> tuple[dict[str, object], list[str]]:
    mapping = _mapping(text)
    housing: dict[str, object] = {}
    warnings: list[str] = []
    for field in BOOL_FIELDS:
        parsed = _boolean(mapping[field]) if field in mapping else None
        if parsed is None:
            warnings.append(f"Housing field could not be parsed: {field}")
        else:
            housing[field] = parsed
    for field, allowed in ENUM_FIELDS.items():
        value = mapping.get(field, "").lower()
        if value not in allowed:
            warnings.append(f"Housing field could not be parsed: {field}")
        else:
            housing[field] = value
    return ({}, warnings) if warnings else (housing, warnings)
