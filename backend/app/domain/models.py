"""Typed domain objects. This module performs no I/O."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DomainModel(BaseModel):
    """Base for typed domain models; extra fields are rejected during validation."""

    model_config = ConfigDict(extra="forbid")


class HourPoint(DomainModel):
    """Represent one UTC hourly forecast point with pollutant values and suspect flags."""

    timestamp: datetime
    values: dict[str, float | None]
    suspect: list[str] = Field(default_factory=list)


class ValidationReport(DomainModel):
    """Carry validated hourly points, data errors, suspect labels, and completeness."""

    hours: list[HourPoint] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    suspect: list[str] = Field(default_factory=list)
    completeness: float = 0.0


class AqiOutlook(DomainModel):
    """Describe an indicative next-24-hour AQI outlook with its local window label."""

    window_label: str
    value: int | None = None
    category: str = "Unavailable"
    category_code: str = "unavailable"
    dominant_pollutant: str | None = None
    label: str = "Next 24 h outlook, indicative forecast (modeled)"


class AqiResult(DomainModel):
    """Carry a computed CPCB-style AQI result with reasons, window, and optional outlook."""

    value: int | None = None
    category: str = "Unavailable"
    category_code: str = "unavailable"
    dominant_pollutant: str | None = None
    label: str = "CPCB-style AQI, indicative (modeled)"
    sub_indices: dict[str, int] = Field(default_factory=dict)
    window_end: str | None = None
    window_label: str = ""
    outlook: AqiOutlook | None = None
    pollutants_used: int = 0
    completeness: float = 0.0
    reasons: list[str] = Field(default_factory=list)


class Range(DomainModel):
    """Represent a low/high numeric interval used by exposure and impact models."""

    low: float
    high: float


class ExposureResult(DomainModel):
    """Carry relative exposure ranges and the factors used to compute them."""

    index: Range
    raw: Range
    factors: dict[str, float]
    sensitivity: float
    label: str = "Illustrative exposure model, not measurement"


class ShiftDecision(DomainModel):
    """Record a routine shift decision with uncertainty and forecast caveats."""

    routine_id: str
    member_id: str
    member_label: str = ""
    activity: str = ""
    action: Literal["shift", "keep", "indoor"]
    usual_start: str
    suggested_start: str
    suggested_start_local: str = ""
    usual_exposure: Range
    best_exposure: Range
    improvement: float
    reason: str
    uncertainty: float
    peak_category: str
    forecast_caveat: str = "Forecasts are modeled and can be wrong."


class ModeResult(DomainModel):
    """Describe one ranked commute mode with time, exposure, and CO2e ranges."""

    mode: str
    time_min: float
    exposure: Range
    co2e_g: Range
    rank: int
    note: str = "Indicative ranges, not a safety rating."


class CommuteComparison(DomainModel):
    """Carry ranked commute modes for a routine at a trip-window PM2.5 mean."""

    routine_id: str
    member_id: str | None
    distance_km: float
    current_mode: str
    modes: list[ModeResult]
    pm25_mean: float
    time_label: str


class IndoorFix(DomainModel):
    """Represent a triggered indoor source rule with its score and caveat."""

    rule_id: str
    recommendation: str
    score: int
    benefit: str
    cost_tier: str
    effort: str
    evidence_level: str
    source: str
    caveat: str


class VentWindow(DomainModel):
    """Describe a heuristic ventilation window with local times and advice."""

    start: str
    end: str
    mean_pm25: float
    category_code: str
    advice: str


class ImpactLedger(DomainModel):
    """Carry baseline versus plan exposure and impact ranges with limitations."""

    baseline_exposure: Range
    plan_exposure: Range
    relative_change: Range
    co2e_avoided_g: Range
    weekly_exposure_saving: Range
    uncertain_benefit: bool
    assumptions: list[str]
    limitations: list[str]


class Evidence(DomainModel):
    """Record rule identifiers, sources, provenance, and assumptions for evidence."""

    rule_id: str
    sources: list[str]
    provenance: str
    fetched_at: str
    assumptions: list[str]


class ImpactItem(DomainModel):
    """Carry optional exposure, change, CO2e, and note fields for one recommendation."""

    exposure_index: Range | None = None
    relative_change: Range | None = None
    co2e_g: Range | None = None
    note: str | None = None


RecommendationKind = Literal["shift", "keep", "commute", "indoor", "window", "community", "general"]


class Recommendation(DomainModel):
    """Represent one ranked recommendation with facts, evidence, and confidence."""

    item_id: str
    kind: RecommendationKind
    member_id: str | None
    action: str
    facts: dict[str, object]
    evidence: Evidence
    assumptions: list[str]
    confidence: Literal["high", "medium", "low"]
    impact: ImpactItem
    rank: int = 0


class CommunitySummary(DomainModel):
    """Carry k-anonymous community action counts or a privacy message when hidden."""

    visible: bool
    action_counts: dict[str, int] = Field(default_factory=dict)
    threshold: int
    message: str = ""
