"""Schema, grounding and banned-claim validation. Failures produce a deterministic fallback."""

from __future__ import annotations

import json
import re

from pydantic import ValidationError

from app.services.llm.contracts import AnalysisBundle, AskOutput, NarrationOutput

NUMBER = re.compile(r"\d+(?:\.\d+)?")


def normalize_number(token: str) -> str:
    """Normalize a numeric token to compact ``g`` formatting."""
    return format(float(token), "g")


def _number_values(value: object) -> set[str] | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return {normalize_number(str(value))}
    return None


def _string_values(value: object) -> set[str] | None:
    if isinstance(value, str):
        return {normalize_number(token) for token in NUMBER.findall(value)}
    return None


def _list_values(value: object) -> set[str] | None:
    if isinstance(value, list):
        return set().union(*(numbers_in(item) for item in value)) if value else set()
    return None


def _dict_values(value: object) -> set[str] | None:
    if isinstance(value, dict):
        return set().union(*(numbers_in(item) for item in value.values())) if value else set()
    return None


def numbers_in(value: object) -> set[str]:
    """Collect normalized numbers found in nested JSON-like values."""
    for collector in (_number_values, _string_values, _list_values, _dict_values):
        numbers = collector(value)
        if numbers is not None:
            return numbers
    return set()


def _fraction_percentages(value: object) -> set[str]:
    percentages: set[str] = set()
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, float) and 0.0 <= item <= 1.0:
            percentages.add(normalize_number(str(item * 100)))
        elif isinstance(item, list):
            stack.extend(item)
        elif isinstance(item, dict):
            stack.extend(item.values())
    return percentages


def allowed_numbers(bundle: AnalysisBundle) -> set[str]:
    """Return numbers allowed in model text from the bundle and supplied item ordinals."""
    facts = bundle.model_dump(mode="json")
    allowed = numbers_in(facts)
    allowed.update(_fraction_percentages(facts))
    allowed.update(str(index) for index in range(1, len(bundle.items) + 1))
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


def _validated_narration(raw: str) -> tuple[NarrationOutput | None, str | None]:
    payload, reason = parse_json(raw)
    if payload is None:
        return None, reason
    try:
        return NarrationOutput.model_validate(payload), None
    except ValidationError:
        return None, "SCHEMA_INVALID"


def _narration_texts(output: NarrationOutput) -> list[str]:
    texts = [output.summary, *output.caveats, *output.followups]
    texts.extend(
        field
        for item in output.items
        for field in (item.headline, item.explanation, item.tradeoff or "")
    )
    return texts


def _known_narration_ids(bundle: AnalysisBundle, output: NarrationOutput) -> bool:
    input_ids = {item.item_id for item in bundle.items}
    return all(item.item_id in input_ids for item in output.items)


def validate_narration(
    raw: str, bundle: AnalysisBundle, claims: list[str]
) -> tuple[NarrationOutput | None, str | None]:
    """Return validated output or a reason code; no repair call is attempted."""
    output, reason = _validated_narration(raw)
    if output is None:
        return None, reason
    if not _known_narration_ids(bundle, output):
        return None, "UNGROUNDED_ID"
    allowed = allowed_numbers(bundle)
    if not all(grounded_text(text, allowed, claims) for text in _narration_texts(output)):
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
