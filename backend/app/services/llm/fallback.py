"""Deterministic narration used when AI is unavailable or output fails validation."""

from __future__ import annotations

from app.services.llm.contracts import AnalysisBundle, AskOutput, NarrationItem, NarrationOutput
from app.services.llm.validation import normalize_number

NO_AI_SUMMARY = "Plain-language summary generated without AI."


def _format_fact(key: str, value: object) -> str:
    shown = normalize_number(str(value)) if isinstance(value, (int, float)) else value
    return f"{key} {shown}"


def fallback_narration(bundle: AnalysisBundle) -> NarrationOutput:
    """Build deterministic narration directly from strict backend items."""
    items = [
        NarrationItem(
            item_id=item.item_id,
            headline=f"{item.rule_id}: {item.action[:86]}",
            explanation=(
                f"{item.action} Facts: "
                + ", ".join(_format_fact(key, value) for key, value in item.facts.items())
                + f". Confidence: {item.confidence}."
            )[:400],
            tradeoff=("Consider: " + "; ".join(item.assumptions[:2]))[:240] or None,
        )
        for item in bundle.items
    ]
    return NarrationOutput(
        summary=(
            f"{NO_AI_SUMMARY} CPCB-style AQI {bundle.data_notes.cpcb_style_aqi} "
            f"({bundle.data_notes.category}); {len(items)} ranked actions."
        )[:400],
        items=items,
        caveats=[
            "Forecasts are modeled and can be wrong.",
            "Informational, not medical advice.",
        ],
        followups=["Which routine should I change first?", "How do I reduce indoor sources?"],
    )


def fallback_answer(bundle: AnalysisBundle, _question: str) -> AskOutput:
    """Build a deterministic answer from the highest-ranked plan item."""
    first = bundle.items[0] if bundle.items else None
    answer = (
        f"Based on the ranked plan, {first.action} Evidence: {first.item_id}."
        if first
        else "There is no plan evidence available for this question yet."
    )
    return AskOutput(
        answer=answer[:500],
        evidence_ids=[first.item_id] if first else [],
        needs_clarification=not bool(first),
    )
