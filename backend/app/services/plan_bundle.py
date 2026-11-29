"""Private bundle construction for grounded plan narration."""

from __future__ import annotations

from typing import Literal, cast

from app.core.security import sanitize_text
from app.services.llm.contracts import AnalysisBundle, DataNotes, ItemContract
from app.services.llm.prompts import PROMPT_VERSION


def _item(record: dict[str, object]) -> ItemContract:
    """Convert one JSON recommendation into a strict LLM item contract."""
    evidence = cast(dict[str, object], record["evidence"])
    return ItemContract(
        item_id=cast(str, record["item_id"]),
        rule_id=cast(str, evidence["rule_id"]),
        member_id=cast(str | None, record["member_id"]),
        action=cast(str, record["action"]),
        facts=cast(dict[str, object], record["facts"]),
        assumptions=cast(list[str], record["assumptions"]),
        confidence=cast(Literal["high", "medium", "low"], record["confidence"]),
    )


def _data_notes(forecast: dict[str, object]) -> DataNotes:
    """Extract strict forecast notes from an enriched forecast payload."""
    aqi = cast(dict[str, object], forecast["aqi"])
    return DataNotes(
        provider=cast(str, forecast["source"]),
        provenance=cast(str, forecast["provenance"]),
        fetched_at=cast(str, forecast["fetched_at"]),
        completeness=cast(float, forecast["completeness"]),
        cpcb_style_aqi=cast(int | None, aqi["value"]),
        category=cast(str, aqi["category"]),
    )


def _summary(household: dict[str, object]) -> str:
    """Describe household size, routines, and location for the LLM bundle."""
    members = cast(list[object], household["members"])
    routines = cast(list[object], household["routines"])
    location = cast(dict[str, object], household["location"])
    return (
        f"{len(members)} members, {len(routines)} routines, "
        f"location {cast(str, location['display_name'])} "
        f"({location.get('timezone', 'Asia/Kolkata')})"
    )


def build_bundle(
    household: dict[str, object],
    forecast: dict[str, object],
    recommendations: list[dict[str, object]],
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
    items = [_item(item) for item in recommendations]
    notes = _data_notes(forecast)
    summary = _summary(household)
    return AnalysisBundle(
        prompt_version=PROMPT_VERSION,
        locale="en",
        data_notes=notes,
        household_summary=summary,
        items=items,
        user_note=sanitize_text(user_note),
    )
