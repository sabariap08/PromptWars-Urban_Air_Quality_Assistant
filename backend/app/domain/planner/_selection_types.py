"""Private typed bundles for routine selection."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import NamedTuple
from zoneinfo import ZoneInfo

from app.domain.config_records import BreakpointsConfig, ExposureConfig
from app.domain.models import HourPoint
from app.domain.records import MemberRecord, RoutineRecord

Candidate = tuple[str, datetime, float]


class PlanContext(NamedTuple):
    """Reference data and thresholds shared by all routines in one plan."""

    breakpoints: BreakpointsConfig
    assumptions: ExposureConfig
    completeness: float
    min_improvement: float
    now: datetime | None = None
    timezone: str | ZoneInfo | None = None


class PlanInputs(NamedTuple):
    """Inputs required to select the best routine time.

    Attributes:
        routine: Routine document containing timing and activity fields.
        member: Member document containing sensitivity attributes.
        hours: Forecast hours used for exposure scoring.
        zone: Resolved timezone for local time calculations.
        breakpoints: CPCB-style AQI breakpoint reference data.
        assumptions: Exposure assumption reference data.
        completeness: Forecast completeness fraction.
        min_improvement: Minimum exposure gain required to shift a routine.
        now: Optional fixed current time for deterministic planning.

    """

    routine: RoutineRecord
    member: MemberRecord
    hours: Sequence[HourPoint]
    zone: ZoneInfo
    breakpoints: BreakpointsConfig
    assumptions: ExposureConfig
    completeness: float
    min_improvement: float
    now: datetime | None


class PlanScores(NamedTuple):
    """Scored candidates and decision metadata for one routine.

    Attributes:
        best: Lowest-exposure candidate.
        usual: Candidate matching the routine's usual start.
        action: Selected action code.
        reason: Human-readable reason for the action.
        improvement: Exposure improvement from usual to best.
        category: Forecast AQI category at the best time.
        uncertainty: Uncertainty band for the decision.
        sensitivity: Member sensitivity classification.

    """

    best: Candidate
    usual: Candidate
    action: str
    reason: str
    improvement: float
    category: str
    uncertainty: float
    sensitivity: str


class DecisionInputs(NamedTuple):
    """Typed inputs for constructing a final routine decision.

    Attributes:
        routine: Routine document containing timing and activity fields.
        member: Member document containing sensitivity attributes.
        zone: Resolved timezone for local time calculations.
        best: Lowest-exposure candidate.
        usual: Candidate matching the routine's usual start.
        action: Selected action code.
        reason: Human-readable reason for the action.
        improvement: Exposure improvement from usual to best.
        category: Forecast AQI category at the best time.
        uncertainty: Uncertainty band for the decision.
        sensitivity: Member sensitivity classification.
        assumptions: Exposure assumption reference data.

    """

    routine: RoutineRecord
    member: MemberRecord
    zone: ZoneInfo
    best: Candidate
    usual: Candidate
    action: str
    reason: str
    improvement: float
    category: str
    uncertainty: float
    sensitivity: str
    assumptions: ExposureConfig
