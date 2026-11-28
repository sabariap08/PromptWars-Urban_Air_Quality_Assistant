"""Grounded follow-ups with a fixed medical refusal and no reply on raw model text."""

from __future__ import annotations

import re
from typing import cast

from app.core.config import Settings
from app.core.security import sanitize_text
from app.services.data_store import banned_claims
from app.services.llm.contracts import AnalysisBundle, AskOutput
from app.services.llm.fallback import fallback_answer
from app.services.llm.groq_client import LLMClient
from app.services.llm.prompts import ASK_SYSTEM, ask_user_prompt
from app.services.llm.validation import validate_ask

MEDICAL_SCOPE = re.compile(
    r"diagnos|cancer|asthma|medicine|medication|dosage|should i take|treat|"
    r"do i have|what disease|my child has|symptom|chest pain|emergency",
    re.IGNORECASE,
)
REFUSAL = (
    "I can't diagnose conditions or give medical advice. Please contact a qualified clinician "
    "or local emergency service. I can explain the plan's evidence instead."
)


class AssistantService:
    """Answer grounded follow-ups with fixed medical refusal and safe fallback."""

    def __init__(self, config: Settings, client: LLMClient | None = None) -> None:
        """Create an assistant service with an optional Groq client."""
        self.config = config
        self.client = client

    async def ask(self, question: str, bundle: AnalysisBundle) -> tuple[AskOutput, str]:
        """Return a bounded answer and its mode for a sanitized question.

        Args:
            question: Client question, sanitized before any model call.
            bundle: Strict backend facts used for grounding.

        Returns:
            The answer plus ``ai``, ``fallback``, or ``refusal`` mode.

        Raises:
            RuntimeError: Only from client calls that are caught and converted to fallback.

        """
        clean = sanitize_text(question)
        if MEDICAL_SCOPE.search(clean):
            return AskOutput(answer=REFUSAL, evidence_ids=[], needs_clarification=False), "refusal"
        if self.client is None:
            return fallback_answer(bundle, clean), "fallback"
        try:
            raw = await self.client.complete(ASK_SYSTEM, ask_user_prompt(bundle, clean))
        except RuntimeError:
            return fallback_answer(bundle, clean), "fallback"
        claims = cast(list[str], banned_claims()["banned_phrases"])
        output, _reason = validate_ask(raw, bundle, claims)
        if output is None:
            return fallback_answer(bundle, clean), "fallback"
        return output, "ai"
