"""Indicative AQI outlook model with explicit horizon and smog persistence."""

from __future__ import annotations

from app.domain._model_base import DomainModel


class AqiOutlook(DomainModel):
    """Describe an indicative next-24-hour AQI outlook with local horizon labels."""

    window_label: str
    horizon_label: str = "next 24 h"
    explicit_horizon: str | None = None
    value: int | None = None
    category: str = "Unavailable"
    category_code: str = "unavailable"
    dominant_pollutant: str | None = None
    label: str = "Next 24 h outlook, indicative forecast (modeled)"
    lingering_hours: int | None = None
    lingering_note: str | None = None
