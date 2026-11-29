"""Typed records for bundled static configuration tables."""

from __future__ import annotations

from typing import NotRequired, TypedDict


class BandConfig(TypedDict):
    """One AQI interpolation band."""

    aqi_low: float
    aqi_high: float
    conc_low: float
    conc_high: float | None


class CategoryConfig(TypedDict):
    """One named AQI category."""

    name: str
    min: int
    max: int
    code: str


class PollutantConfig(TypedDict):
    """Breakpoint bands for one pollutant."""

    averaging_hours: int
    unit: str
    conversion: NotRequired[str]
    bands: list[BandConfig]


class BreakpointsConfig(TypedDict):
    """CPCB-style AQI breakpoints and categories."""

    label: str
    reviewed: str
    source_urls: list[str]
    note: str
    categories: list[CategoryConfig]
    pollutants: dict[str, PollutantConfig]


class FactorConfig(TypedDict):
    """Low/high illustrative factor with provenance fields."""

    low: float
    high: float
    rationale: str
    confidence: str


class UncertaintyConfig(TypedDict):
    """Uncertainty penalties used by planner scoring."""

    lead_hour_penalty: float
    low_completeness_penalty: float
    minimum_improvement: float
    round_significant_figures: int


class ExposureConfig(TypedDict):
    """Illustrative relative exposure assumptions."""

    label: str
    reviewed: str
    source: str
    baseline_exposure_index: float
    breathing_factor: dict[str, FactorConfig]
    microenvironment_factor: dict[str, FactorConfig]
    sensitivity_multiplier: dict[str, float]
    uncertainty: UncertaintyConfig


class EmissionModeConfig(TypedDict):
    """Indicative CO2e and speed values for one travel mode."""

    low: float
    high: float
    speed_kmh: float
    default_occupancy: NotRequired[int]


class EmissionFactorsConfig(TypedDict):
    """Indicative passenger transport emission factors."""

    label: str
    reviewed: str
    unit: str
    source: str
    indicative: bool
    modes: dict[str, EmissionModeConfig]


IndoorTriggerConfig = TypedDict(
    "IndoorTriggerConfig",
    {
        "field": str,
        "equals": NotRequired[bool | str],
        "in": NotRequired[list[str]],
    },
)


class IndoorScoringConfig(TypedDict):
    """Weights used to rank triggered indoor rules."""

    benefit: dict[str, float]
    cost_tier: dict[str, float]
    effort: dict[str, float]
    evidence_level: dict[str, float]
    order: list[str]


class IndoorRuleConfig(TypedDict):
    """One grounded indoor source-control rule."""

    rule_id: str
    trigger: IndoorTriggerConfig
    recommendation: str
    benefit: str
    source: str
    cost_tier: str
    effort: str
    evidence_level: str
    last_reviewed: str
    caveat: str


class IndoorRulesConfig(TypedDict):
    """Indoor rules and their scoring weights."""

    reviewed: str
    scoring: IndoorScoringConfig
    rules: list[IndoorRuleConfig]


class BannedClaimsConfig(TypedDict):
    """Phrases that grounded model output must avoid."""

    banned_phrases: list[str]


class CommunityActionConfig(TypedDict):
    """Allowed pledge action shown to users."""

    id: str
    label: str


class CommunityActionsConfig(TypedDict):
    """Allowed community pledge actions."""

    actions: list[CommunityActionConfig]
