"""Load static evidence tables once at startup; the domain itself stays free of I/O."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import cast

from app.core.json_types import JsonObject
from app.domain.config_records import (
    BannedClaimsConfig,
    BreakpointsConfig,
    CommunityActionsConfig,
    EmissionFactorsConfig,
    ExposureConfig,
    IndoorRulesConfig,
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
JSON_OBJECT_ERROR = "must contain a JSON object"


def _json_object_error(filename: str) -> TypeError:
    """Return a typed error describing a non-object JSON document.

    Args:
        filename: Name of the bundled data file being loaded.

    Returns:
        A TypeError with the filename and expected JSON shape.

    """
    return TypeError(f"{filename} {JSON_OBJECT_ERROR}")


@lru_cache(maxsize=16)
def load_json(filename: str) -> JsonObject:
    """Load and cache a JSON object from the bundled data directory.

    Raises:
        TypeError: If the file does not contain a JSON object.

    """
    payload = json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise _json_object_error(filename)
    return cast(JsonObject, payload)


def breakpoints() -> BreakpointsConfig:
    """Return cached CPCB breakpoint tables for AQI computation."""
    return cast(BreakpointsConfig, load_json("cpcb_breakpoints.json"))


def exposure_assumptions() -> ExposureConfig:
    """Return cached exposure assumption factors and labels."""
    return cast(ExposureConfig, load_json("exposure_assumptions.json"))


def emission_factors() -> EmissionFactorsConfig:
    """Return cached passenger transport emission factors."""
    return cast(EmissionFactorsConfig, load_json("emission_factors.json"))


def indoor_rules() -> IndoorRulesConfig:
    """Return cached indoor source audit rules."""
    return cast(IndoorRulesConfig, load_json("indoor_rules.json"))


def banned_claims() -> BannedClaimsConfig:
    """Return cached banned phrases used to validate model text."""
    return cast(BannedClaimsConfig, load_json("banned_claims.json"))


def community_actions() -> CommunityActionsConfig:
    """Return cached allowed community pledge actions."""
    return cast(CommunityActionsConfig, load_json("community_actions.json"))
