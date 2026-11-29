"""Private bundle construction for grounded plan narration."""

from __future__ import annotations

from app.core.security import sanitize_text
from app.domain.records import ForecastPayload, HouseholdRecord, RecommendationRecord
from app.services.llm.contracts import AnalysisBundle, DataNotes, ItemContract
from app.services.llm.prompts import PROMPT_VERSION


def _item(record: RecommendationRecord) -> ItemContract:
    """Convert one JSON recommendation into a strict LLM item contract."""
    return ItemContract(
        item_id=record["item_id"],
        rule_id=record["evidence"]["rule_id"],
        member_id=record["member_id"],
        action=record["action"],
        facts=record["facts"],
        assumptions=record["assumptions"],
        confidence=record["confidence"],
    )


def _data_notes(forecast: ForecastPayload) -> DataNotes:
    """Extract strict forecast notes from an enriched forecast payload."""
    return DataNotes(
        provider=forecast["source"],
        provenance=forecast["provenance"],
        fetched_at=forecast["fetched_at"],
        completeness=forecast["completeness"],
        cpcb_style_aqi=forecast["aqi"]["value"],
        category=forecast["aqi"]["category"],
    )


def _summary(household: HouseholdRecord) -> str:
    """Describe household size, routines, and location for the LLM bundle."""
    return (
        f"{len(household['members'])} members, {len(household['routines'])} routines, "
        f"location {household['location']['display_name']} "
        f"({household['location'].get('timezone', 'Asia/Kolkata')})"
    )


def build_bundle(
    household: HouseholdRecord,
    forecast: ForecastPayload,
    recommendations: list[RecommendationRecord],
    user_note: str,
) -> AnalysisBundle:
    """Build a strict LLM bundle from household, forecast, and recommendations.

    Args:
        household: Household record containing members, routines, and location.
        forecast: Enriched forecast payload with provenance and AQI data.
        recommendations: JSON-safe backend recommendations exposed to the model.
        user_note: Free-form user note that is sanitized before inclusion.

    Returns:
        A versioned strict bundle whose numbers originate in the backend.

    """
    return AnalysisBundle(
        prompt_version=PROMPT_VERSION,
        locale="en",
        data_notes=_data_notes(forecast),
        household_summary=_summary(household),
        items=[_item(item) for item in recommendations],
        user_note=sanitize_text(user_note),
    )
