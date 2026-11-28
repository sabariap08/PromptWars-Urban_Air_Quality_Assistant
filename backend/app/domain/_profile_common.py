"""Shared deterministic parsing primitives for free-text profile answers."""

from __future__ import annotations

import re

KEY_VALUE_PATTERN = re.compile(r"^([A-Za-z_]+)\s*[=:]\s*(.+)$")
NUMBER_PATTERN = re.compile(r"^-?\d+(?:\.\d+)?")
LIST_PATTERN = re.compile(r"[,|\n;]+")


def _mapping(text: str) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for part in LIST_PATTERN.split(text):
        match = KEY_VALUE_PATTERN.match(part.strip())
        if match is not None:
            mapping[match.group(1).strip().lower()] = match.group(2).strip()
    return mapping


def _number(value: str | None) -> float | None:
    if value is None:
        return None
    match = NUMBER_PATTERN.match(value.strip())
    return float(match.group(0)) if match is not None else None
