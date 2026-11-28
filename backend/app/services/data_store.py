"""Load static evidence tables once at startup; the domain itself stays free of I/O."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import cast

from app.core.json_types import JsonObject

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


def breakpoints() -> dict[str, object]:
    """Return cached CPCB breakpoint tables for AQI computation."""
    return cast(dict[str, object], load_json("cpcb_breakpoints.json"))


def exposure_assumptions() -> dict[str, object]:
    """Return cached exposure assumption factors and labels."""
    return cast(dict[str, object], load_json("exposure_assumptions.json"))


def emission_factors() -> dict[str, object]:
    """Return cached passenger transport emission factors."""
    return cast(dict[str, object], load_json("emission_factors.json"))


def indoor_rules() -> dict[str, object]:
    """Return cached indoor source audit rules."""
    return cast(dict[str, object], load_json("indoor_rules.json"))


def banned_claims() -> dict[str, object]:
    """Return cached banned phrases used to validate model text."""
    return cast(dict[str, object], load_json("banned_claims.json"))


def community_actions() -> dict[str, object]:
    """Return cached allowed community pledge actions."""
    return cast(dict[str, object], load_json("community_actions.json"))


def health_cautions() -> dict[str, object]:
    """Return cached health caution text for plan caveats."""
    return cast(dict[str, object], load_json("health_cautions.json"))
