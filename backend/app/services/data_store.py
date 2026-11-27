"""Load static evidence tables once at startup; the domain itself stays free of I/O."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@lru_cache(maxsize=16)
def load_json(filename: str) -> dict[str, Any]:
    payload = json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{filename} must contain a JSON object")
    return payload


def breakpoints() -> dict[str, Any]:
    return load_json("cpcb_breakpoints.json")


def exposure_assumptions() -> dict[str, Any]:
    return load_json("exposure_assumptions.json")


def emission_factors() -> dict[str, Any]:
    return load_json("emission_factors.json")


def indoor_rules() -> dict[str, Any]:
    return load_json("indoor_rules.json")


def banned_claims() -> dict[str, Any]:
    return load_json("banned_claims.json")


def community_actions() -> dict[str, Any]:
    return load_json("community_actions.json")


def health_cautions() -> dict[str, Any]:
    return load_json("health_cautions.json")
