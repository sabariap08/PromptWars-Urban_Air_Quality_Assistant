"""Planner package exports and compatibility wrappers."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from app.domain.aqi import category_for, interpolate
from app.domain.exposure import exposure_range
from app.domain.models import HourPoint, ShiftDecision
from app.domain.numeric import prefix_sums, round_significant, weighted_window_mean
from app.domain.time_windows import (
    as_utc,
    format_local,
    hour_offset,
    next_occurrence,
    resolve_timezone,
    split_windows,
)

from ._selection_types import PlanContext
from .candidates import STEP_MINUTES, candidate_starts, clock_to_hours, pm_series
from .scoring import (
    CAP_CODES,
    SENSITIVE_CODES,
    member_label,
    pm_category,
    sensitivity_key,
    uncertainty_for,
)
from .selection import plan_routine, plan_routines

__all__ = [
    "CAP_CODES",
    "SENSITIVE_CODES",
    "STEP_MINUTES",
    "UTC",
    "Any",
    "HourPoint",
    "PlanContext",
    "Sequence",
    "ShiftDecision",
    "ZoneInfo",
    "as_utc",
    "candidate_starts",
    "category_for",
    "clock_to_hours",
    "datetime",
    "exposure_range",
    "format_local",
    "hour_offset",
    "interpolate",
    "member_label",
    "next_occurrence",
    "plan_routine",
    "plan_routines",
    "pm_category",
    "pm_series",
    "prefix_sums",
    "resolve_timezone",
    "round_significant",
    "sensitivity_key",
    "split_windows",
    "uncertainty_for",
    "weighted_window_mean",
]
