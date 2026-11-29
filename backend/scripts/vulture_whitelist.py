"""Vulture whitelist for framework-discovered names and serialized fields."""

from app.api.households import get_household, replace_household
from app.api.profile import parse_profile
from app.core.config import Settings
from app.domain._model_base import DomainModel
from app.domain.models import (
    AqiResult,
    Evidence,
    ImpactItem,
    ImpactLedger,
    IndoorFix,
    Recommendation,
)
from app.main import api_base, favicon, root
from app.schemas.api.air import ForecastOut, HourOut
from app.schemas.api.assistant import IndoorAuditOut, IndoorAuditRequest
from app.schemas.api.common import HealthOut, HistoryOut, StatusOut, StrictModel
from app.schemas.api.household import (
    HouseholdCreate,
    HouseholdOut,
    Housing,
    Location,
    LocationResult,
    Member,
    Routine,
)
from app.schemas.api.plan import PlanOut, SimulateOut
from app.services.llm.contracts import AnalysisBundle, DataNotes, Strict
from tests.conftest import reset_limits
from tests.integration.test_mongo import pytestmark

aqi_high = None
averaging_hours = None
banned_phrases = None
baseline_exposure_index = None
breathing_factor = None
conc_high = None
conc_low = None
conversion = None
household_ref = None
indicative = None
iso_week = None
last_reviewed = None
lead_hour_penalty = None
low_completeness_penalty = None
microenvironment_factor = None
minimum_improvement = None
rationale = None
reviewed = None
round_significant_figures = None
sensitivity_multiplier = None
source_urls = None
speed_kmh = None
token_hash = None
unit = None

__all__ = (
    "aqi_high",
    "averaging_hours",
    "banned_phrases",
    "baseline_exposure_index",
    "breathing_factor",
    "conc_high",
    "conc_low",
    "conversion",
    "household_ref",
    "indicative",
    "iso_week",
    "last_reviewed",
    "lead_hour_penalty",
    "low_completeness_penalty",
    "microenvironment_factor",
    "minimum_improvement",
    "rationale",
    "reviewed",
    "round_significant_figures",
    "sensitivity_multiplier",
    "source_urls",
    "speed_kmh",
    "token_hash",
    "unit",
)

_WHITELIST = (
    get_household,
    replace_household,
    parse_profile,
    api_base,
    favicon,
    root,
    object().__module__,
    Settings.model_config,
    Settings.require_production_secrets,
    DomainModel.model_config,
    StrictModel.model_config,
    Strict.model_config,
    AqiResult.pollutants_used,
    IndoorFix.benefit,
    ImpactLedger.baseline_exposure,
    ImpactLedger.plan_exposure,
    ImpactLedger.co2e_avoided_g,
    ImpactLedger.weekly_exposure_saving,
    Evidence.sources,
    ImpactItem.exposure_index,
    Recommendation.impact,
    HourOut.pm2_5,
    HourOut.pm10,
    HourOut.nitrogen_dioxide,
    HourOut.sulphur_dioxide,
    HourOut.ozone,
    HourOut.carbon_monoxide,
    HourOut.temperature_2m,
    HourOut.relative_humidity_2m,
    HourOut.wind_speed_10m,
    HourOut.boundary_layer_height,
    ForecastOut.fetched_at_label,
    ForecastOut.timezone_defaulted,
    ForecastOut.timezone_abbreviation,
    ForecastOut.data_age_minutes,
    ForecastOut.demo,
    IndoorAuditRequest.check_timezone,
    Routine.check_time,
    Location.check_timezone,
    HouseholdCreate.check_code,
    HouseholdCreate.routines_per_member,
    IndoorAuditOut.ventilation,
    IndoorAuditOut.timezone_defaulted,
    IndoorAuditOut.timezone_abbreviation,
    StatusOut.ai,
    StatusOut.air_provider,
    StatusOut.last_forecast_age_minutes,
    StatusOut.demo_mode,
    HealthOut.version,
    HistoryOut.total_shown,
    Member.age_band,
    Housing.ventilation,
    Housing.gaps,
    Housing.cooking_fuel,
    Housing.cooking_exhaust,
    Housing.incense_or_coils,
    Housing.dry_sweeping,
    Housing.heating_type,
    Housing.purifier,
    Housing.indoor_smoking,
    HouseholdOut.created_at,
    HouseholdOut.updated_at,
    HouseholdOut.last_seen_at,
    HouseholdOut.timezone_defaulted,
    LocationResult.country,
    LocationResult.admin1,
    PlanOut.generated_at_label,
    PlanOut.impact,
    SimulateOut.timezone_defaulted,
    DataNotes.provider,
    AnalysisBundle.prompt_version,
    AnalysisBundle.locale,
    AnalysisBundle.household_summary,
    reset_limits,
    pytestmark,
)
