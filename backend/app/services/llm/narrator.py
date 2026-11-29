"""Narration orchestration: one bounded call, strict validation, TTL cache, fallback."""

from __future__ import annotations

from dataclasses import dataclass

from groq import APIConnectionError, APITimeoutError

from app.core.cache import stable_hash
from app.core.config import Settings
from app.repositories.interfaces import NarrationRepository
from app.services.data_store import banned_claims
from app.services.llm.contracts import AnalysisBundle, NarrationOutput
from app.services.llm.fallback import fallback_narration
from app.services.llm.groq_client import LLMClient, reason_code
from app.services.llm.prompts import (
    NARRATOR_SYSTEM,
    PROMPT_VERSION,
    narration_user_prompt,
)
from app.services.llm.validation import validate_narration


@dataclass(frozen=True)
class NarrationWrite:
    """Validated narration output and the cache policy for storing it."""

    key: str
    output: NarrationOutput
    mode: str
    reason: str | None
    cache: bool


class NarrationService:
    """Narrate plans with one bounded model call, caching, and safe fallback."""

    def __init__(
        self,
        repository: NarrationRepository,
        config: Settings,
        client: LLMClient | None = None,
    ) -> None:
        """Create a narration service with a cache repository and optional client."""
        self.repository = repository
        self.config = config
        self.client = client

    def _key(self, bundle: AnalysisBundle) -> str:
        """Return the stable cache key for a bundle, model, and prompt version."""
        return stable_hash(
            {
                "bundle": bundle.model_dump(mode="json"),
                "model": self.config.groq_model,
                "prompt_version": PROMPT_VERSION,
            }
        )

    def _cache_record(self, cached: dict[str, object]) -> dict[str, object]:
        """Normalize legacy double-wrapped cache documents into the current record shape."""
        output = cached.get("output")
        if isinstance(output, dict) and "output" in output and "mode" in output:
            return output
        return cached

    async def _cached(self, cached: dict[str, object]) -> tuple[NarrationOutput, str, str | None]:
        """Return a validated narration result read from the cache."""
        record = self._cache_record(cached)
        output = NarrationOutput.model_validate(record["output"])
        reason = record.get("reason_code")
        return output, str(record["mode"]), reason if isinstance(reason, str) else None

    async def _fallback(
        self, key: str, bundle: AnalysisBundle, reason: str | None, cache: bool
    ) -> tuple[NarrationOutput, str, str | None]:
        """Return a safe fallback narration, caching it only when requested."""
        write = NarrationWrite(key, fallback_narration(bundle), "fallback", reason, cache)
        return await self._result(write)

    async def narrate(self, bundle: AnalysisBundle) -> tuple[NarrationOutput, str, str | None]:
        """Return narration, mode, and reason code, reusing valid cache entries."""
        key = self._key(bundle)
        cached = await self.repository.get(key)
        if cached:
            return await self._cached(cached)
        if self.client is None:
            return await self._fallback(key, bundle, "NO_AI", True)
        try:
            raw = await self.client.complete(NARRATOR_SYSTEM, narration_user_prompt(bundle))
        except (RuntimeError, APITimeoutError, APIConnectionError, TimeoutError) as exc:
            return await self._fallback(key, bundle, reason_code(exc), False)
        claims = banned_claims()["banned_phrases"]
        validated, validation_reason = validate_narration(raw, bundle, claims)
        if validated is None:
            return await self._fallback(key, bundle, validation_reason, False)
        return await self._result(NarrationWrite(key, validated, "ai", None, True))

    async def _result(self, write: NarrationWrite) -> tuple[NarrationOutput, str, str | None]:
        if write.cache:
            payload: dict[str, object] = {
                "output": write.output.model_dump(mode="json"),
                "mode": write.mode,
                "reason_code": write.reason,
            }
            await self.repository.put(write.key, payload, self.config.narration_ttl_seconds)
        return write.output, write.mode, write.reason
