"""Shared profile vocabulary and numeric limits used by parsing and API schemas."""

from __future__ import annotations

import re
from typing import Literal, get_args

AGE_BANDS = Literal["child", "teen", "adult", "elderly"]
ACTIVITIES = Literal[
    "outdoor_play", "school_commute", "work_commute", "exercise", "errands", "gardening"
]
MODES = Literal["walk", "cycle", "two_wheeler", "car", "auto_rickshaw", "bus", "metro", "indoor"]
FUELS = Literal["electricity", "lpg", "biomass", "kerosene"]
HEATING = Literal["none", "electric", "lpg", "coal", "charcoal", "wood"]
VENTILATION = Literal["rarely", "sometimes", "often", "always"]
AGE_BAND_VALUES: tuple[str, ...] = get_args(AGE_BANDS)
ACTIVITY_VALUES: tuple[str, ...] = get_args(ACTIVITIES)
MODE_VALUES: tuple[str, ...] = get_args(MODES)
FUEL_VALUES: tuple[str, ...] = get_args(FUELS)
HEATING_VALUES: tuple[str, ...] = get_args(HEATING)
VENTILATION_VALUES: tuple[str, ...] = get_args(VENTILATION)
COMMUNITY_CODE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{4,24}$")
TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
MAX_MEMBERS = 8
MAX_ROUTINES_PER_MEMBER = 8
MAX_ROUTINES_TOTAL = 32
MIN_DISTANCE_KM = 0.0
MAX_DISTANCE_KM = 200.0
MIN_DURATION_MIN = 5
MAX_DURATION_MIN = 240
