"""Strict contracts for the GenAI boundary. All numbers originate in the backend bundle."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    """Base contract for the LLM boundary; extra fields are rejected."""

    model_config = ConfigDict(extra="forbid")


class ItemContract(Strict):
    """Carry one backend-owned recommendation item exposed to the model."""

    item_id: str
    rule_id: str
    member_id: str | None
    action: str
    facts: dict[str, object] = Field(default_factory=dict)
    assumptions: list[str] = Field(default_factory=list)
    confidence: Literal["high", "medium", "low"]


class DataNotes(Strict):
    """Carry forecast provenance and AQI notes available to the model."""

    provider: str
    provenance: str
    fetched_at: str
    completeness: float
    cpcb_style_aqi: int | None
    category: str


class AnalysisBundle(Strict):
    """Carry versioned, strictly typed facts for prompts and validation."""

    prompt_version: str
    locale: str
    data_notes: DataNotes
    household_summary: str
    items: list[ItemContract]
    user_note: str = ""


class NarrationItem(Strict):
    """Validate one bounded narration item tied to a backend item ID."""

    item_id: str
    headline: str = Field(max_length=120)
    explanation: str = Field(max_length=400)
    tradeoff: str | None = Field(default=None, max_length=240)


class NarrationOutput(Strict):
    """Validate bounded narration summary, items, caveats, and follow-ups."""

    summary: str = Field(max_length=400)
    items: list[NarrationItem]
    caveats: list[str] = Field(default_factory=list, max_length=8)
    followups: list[str] = Field(default_factory=list, max_length=5)


class AskOutput(Strict):
    """Validate a bounded answer with evidence IDs from the backend bundle."""

    answer: str = Field(max_length=500)
    evidence_ids: list[str] = Field(default_factory=list, max_length=5)
    needs_clarification: bool = False
