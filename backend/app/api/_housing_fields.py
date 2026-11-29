"""Shared conversion from validated housing schemas to stored records."""

from __future__ import annotations

from app.domain.records import HousingRecord
from app.schemas.api.household import Housing


def housing_record(housing: Housing) -> HousingRecord:
    """Convert validated questionnaire answers into a stored housing record."""
    return {
        "ventilation": housing.ventilation,
        "gaps": housing.gaps,
        "cooking_fuel": housing.cooking_fuel,
        "cooking_exhaust": housing.cooking_exhaust,
        "incense_or_coils": housing.incense_or_coils,
        "dry_sweeping": housing.dry_sweeping,
        "heating_type": housing.heating_type,
        "purifier": housing.purifier,
        "indoor_smoking": housing.indoor_smoking,
    }
