"""GenAI validation, grounding, banned claims, failures, fallback and caching."""

from __future__ import annotations

import json
from typing import Any

import pytest

from app.repositories.in_memory import MemoryNarrations
from app.services.assistant import AssistantService
from app.services.data_store import banned_claims
from app.services.llm.contracts import AnalysisBundle, DataNotes, ItemContract
from app.services.llm.narrator import NarrationService
from app.services.llm.prompts import PROMPT_VERSION
from app.services.llm.validation import banned, parse_json
from tests.settings_factory import make_settings

BUNDLE = AnalysisBundle(
    prompt_version=PROMPT_VERSION,
    locale="en",
    data_notes=DataNotes(
        provider="Open-Meteo",
        provenance="modeled",
        fetched_at="2026-11-27T00:00:00+00:00",
        completeness=0.95,
        cpcb_style_aqi=120,
        category="Moderately Polluted",
    ),
    household_summary="2 members",
    items=[
        ItemContract(
            item_id="shift-r1",
            rule_id="PLAN-SHIFT-SHIFT",
            member_id="m1",
            action="Move activity to 07:00",
            facts={"improvement": 0.4},
            assumptions=["forecasts can be wrong"],
            confidence="medium",
        )
    ],
)

VALID = json.dumps(
    {
        "summary": "AQI 120. One ranked action.",
        "items": [
            {
                "item_id": "shift-r1",
                "headline": "Move outdoors earlier",
                "explanation": "Use 07:00.",
                "tradeoff": None,
            }
        ],
        "caveats": ["Forecasts can be wrong."],
        "followups": ["What about indoors?"],
    }
)


class FakeClient:
    def __init__(self, *responses: Any) -> None:
        self.responses = list(responses)
        self.calls = 0

    async def complete(self, system: str, user: str) -> str:
        del system, user
        self.calls += 1
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return str(response)


def service(client: FakeClient) -> NarrationService:
    return NarrationService(MemoryNarrations(), make_settings(app_env="demo"), client)


@pytest.mark.asyncio
async def test_valid_output_is_accepted() -> None:
    client = FakeClient(VALID)
    output, mode, reason = await service(client).narrate(BUNDLE)
    assert mode == "ai" and reason is None
    assert output.items[0].item_id == "shift-r1"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "response",
    [
        "not json",
        json.dumps({"summary": "x"}),
        VALID.replace("shift-r1", "made-up-id"),
        json.dumps({"summary": "AQI 999", "items": [], "caveats": [], "followups": []}),
        json.dumps(
            {"summary": "This guarantees safety", "items": [], "caveats": [], "followups": []}
        ),
        RuntimeError("LLM_TIMEOUT"),
        RuntimeError("LLM_429"),
    ],
)
async def test_failures_fall_back_with_reason(response: Any) -> None:
    client = FakeClient(response)
    output, mode, reason = await service(client).narrate(BUNDLE)
    assert mode == "fallback"
    assert reason is not None
    assert "without AI" in output.summary
    assert output.items[0].item_id == "shift-r1"


@pytest.mark.asyncio
async def test_cache_hit_avoids_second_model_call() -> None:
    narrator = service(FakeClient(VALID))
    await narrator.narrate(BUNDLE)
    await narrator.narrate(BUNDLE)
    assert narrator.client.calls == 1  # type: ignore[attr-defined]


@pytest.mark.asyncio
async def test_no_client_uses_deterministic_fallback() -> None:
    narrator = NarrationService(MemoryNarrations(), make_settings(app_env="demo"), None)
    _, mode, reason = await narrator.narrate(BUNDLE)
    assert (mode, reason) == ("fallback", "NO_AI")


@pytest.mark.asyncio
async def test_medical_question_is_refused_without_model_call() -> None:
    client = FakeClient()
    output, mode = await AssistantService(make_settings(app_env="demo"), client).ask(
        "Do I have asthma?", BUNDLE
    )
    assert mode == "refusal"
    assert "qualified clinician" in output.answer
    assert client.calls == 0


@pytest.mark.asyncio
async def test_ask_validates_evidence_ids() -> None:
    valid = json.dumps(
        {"answer": "Use 07:00.", "evidence_ids": ["shift-r1"], "needs_clarification": False}
    )
    output, mode = await AssistantService(make_settings(app_env="demo"), FakeClient(valid)).ask(
        "What should I do?", BUNDLE
    )
    assert mode == "ai" and output.evidence_ids == ["shift-r1"]
    invalid = json.dumps(
        {"answer": "Use 07:00.", "evidence_ids": ["fake"], "needs_clarification": False}
    )
    output, mode = await AssistantService(make_settings(app_env="demo"), FakeClient(invalid)).ask(
        "What should I do?", BUNDLE
    )
    assert mode == "fallback"


def test_banned_phrases_match_whole_words_only() -> None:
    claims = banned_claims()["banned_phrases"]
    assert banned("This cures asthma", claims)
    assert banned("This will cure asthma", ["cure"])
    assert not banned("You can secure and procure equipment", claims)
    assert not banned("A secure procurement process", ["cure"])


def test_parse_json_success_reports_no_reason() -> None:
    payload, reason = parse_json('{"summary": "ok"}')
    assert payload == {"summary": "ok"}
    assert reason is None
    invalid, invalid_reason = parse_json("not json")
    assert invalid is None
    assert invalid_reason == "INVALID_JSON"
