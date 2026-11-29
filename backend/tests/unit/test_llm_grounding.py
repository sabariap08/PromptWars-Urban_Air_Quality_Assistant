"""Grounding regression tests for equivalent numeric formats in Groq text."""

from __future__ import annotations

import json

from app.services.llm.contracts import AnalysisBundle, DataNotes, ItemContract
from app.services.llm.prompts import PROMPT_VERSION
from app.services.llm.validation import (
    allowed_numbers,
    grounded_text,
    validate_ask,
    validate_narration,
)

BUNDLE = AnalysisBundle(
    prompt_version=PROMPT_VERSION,
    locale="en",
    data_notes=DataNotes(
        provider="Open-Meteo",
        provenance="modeled",
        fetched_at="2026-11-28T00:00:00+00:00",
        completeness=0.9,
        cpcb_style_aqi=120,
        category="Moderately Polluted",
    ),
    household_summary="2 members",
    items=[
        ItemContract(
            item_id="shift-r1",
            rule_id="PLAN-SHIFT-SHIFT",
            member_id="m1",
            action="Move activity earlier",
            facts={"improvement": 0.9},
            assumptions=["forecasts can be wrong"],
            confidence="medium",
        )
    ],
)


def narration(summary: str) -> str:
    """Build a valid narration payload with a controlled summary."""
    return json.dumps(
        {
            "summary": summary,
            "items": [
                {
                    "item_id": "shift-r1",
                    "headline": "Move outdoors earlier",
                    "explanation": "Use the earlier window.",
                    "tradeoff": None,
                }
            ],
            "caveats": [],
            "followups": [],
        }
    )


def test_allowed_numbers_include_percentage_equivalent() -> None:
    allowed = allowed_numbers(BUNDLE)
    assert "0.9" in allowed
    assert "90" in allowed


def test_grounded_text_accepts_percentage_equivalent() -> None:
    assert grounded_text("Forecast completeness is 90%.", allowed_numbers(BUNDLE), [])


def test_allowed_ordinals_come_from_supplied_items() -> None:
    bundle = BUNDLE.model_copy(update={"items": [BUNDLE.items[0]] * 3})
    allowed = allowed_numbers(bundle)
    assert {"1", "2", "3"}.issubset(allowed)
    assert "7" not in allowed


def test_validate_narration_rejects_invented_ordinal() -> None:
    output, reason = validate_narration(narration("The 7th item is best."), BUNDLE, [])
    assert output is None
    assert reason == "UNGROUNDED_TEXT"


def test_validate_narration_accepts_percentage_equivalent() -> None:
    output, reason = validate_narration(narration("Forecast completeness is 90%."), BUNDLE, [])
    assert reason is None
    assert output is not None


def test_validate_ask_rejects_ungrounded_percentage() -> None:
    raw = json.dumps(
        {
            "answer": "Forecast completeness is 91%.",
            "evidence_ids": ["shift-r1"],
            "needs_clarification": False,
        }
    )
    output, reason = validate_ask(raw, BUNDLE, [])
    assert output is None
    assert reason == "UNGROUNDED_TEXT"
