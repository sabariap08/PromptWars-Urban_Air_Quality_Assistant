"""Schema, grounding and banned-claim validation. Failures produce a deterministic fallback."""

from __future__ import annotations

import json
import re

from pydantic import ValidationError

from app.services.llm.contracts import AnalysisBundle, AskOutput, NarrationOutput

NUMBER = re.compile(r"\d+(?:\.\d+)?")
ORDINAL_WORDS = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"}


def normalize_number(token: str) -> str:
    """Normalize a numeric token to compact ``g`` formatting."""
    return format(float(token), "g")


def numbers_in(value: object) -> set[str]:
    """Collect normalized numbers found in nested JSON-like values."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return {normalize_number(str(value))}
    if isinstance(value, str):
        return {normalize_number(token) for token in NUMBER.findall(value)}
    if isinstance(value, list):
        return set().union(*(numbers_in(item) for item in value)) if value else set()
    if isinstance(value, dict):
        return set().union(*(numbers_in(item) for item in value.values())) if value else set()
    return set()


def allowed_numbers(bundle: AnalysisBundle) -> set[str]:
    """Return numbers allowed in model text from the bundle and small ordinals."""
    allowed = numbers_in(bundle.model_dump(mode="json"))
    allowed.update(str(number) for number in range(0, 11))
    return allowed


def banned(text: str, phrases: list[str]) -> bool:
    """Return whether text contains any banned phrase as a word boundary match."""
    lowered = text.lower()
    return any(
        re.search(rf"\b{re.escape(phrase.lower())}\b", lowered) is not None for phrase in phrases
    )


def grounded_text(text: str, allowed: set[str], claims: list[str]) -> bool:
    """Return whether text is free of banned phrases and has only allowed numbers."""
    return not banned(text, claims) and numbers_in(text).issubset(allowed)


def parse_json(raw: str) -> tuple[dict[str, object] | None, str | None]:
    """Parse a JSON object from raw model text, returning a reason on failure."""
    try:
        payload = json.loads(raw)
    except (ValueError, TypeError):
        return None, "INVALID_JSON"
    if isinstance(payload, dict):
        return payload, None
    return None, "INVALID_JSON"


def validate_narration(
    raw: str, bundle: AnalysisBundle, claims: list[str]
) -> tuple[NarrationOutput | None, str | None]:
    """Return validated output or a reason code; no repair call is attempted."""
    payload, reason = parse_json(raw)
    if payload is None:
        return None, reason
    try:
        output = NarrationOutput.model_validate(payload)
    except ValidationError:
        return None, "SCHEMA_INVALID"
    input_ids = {item.item_id for item in bundle.items}
    if any(item.item_id not in input_ids for item in output.items):
        return None, "UNGROUNDED_ID"
    allowed = allowed_numbers(bundle)
    texts = [output.summary, *output.caveats, *output.followups]
    texts += [
        field
        for item in output.items
        for field in (item.headline, item.explanation, item.tradeoff or "")
    ]
    if not all(grounded_text(text, allowed, claims) for text in texts):
        return None, "UNGROUNDED_TEXT"
    return output, None


def validate_ask(
    raw: str, bundle: AnalysisBundle, claims: list[str]
) -> tuple[AskOutput | None, str | None]:
    """Validate a follow-up answer for schema, known IDs, and grounded text."""
    payload, reason = parse_json(raw)
    if payload is None:
        return None, reason
    try:
        output = AskOutput.model_validate(payload)
    except ValidationError:
        return None, "SCHEMA_INVALID"
    input_ids = {item.item_id for item in bundle.items}
    if not set(output.evidence_ids).issubset(input_ids):
        return None, "UNGROUNDED_ID"
    allowed = allowed_numbers(bundle)
    if not grounded_text(output.answer, allowed, claims):
        return None, "UNGROUNDED_TEXT"
    return output, None
