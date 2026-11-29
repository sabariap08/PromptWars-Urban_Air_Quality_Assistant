"""Groq SDK wrapper with timeout, one bounded retry and JSON mode."""

from __future__ import annotations

import asyncio
import re
from typing import Protocol

from groq import APIConnectionError, APITimeoutError, AsyncGroq, GroqError
from groq.types.chat import ChatCompletionMessageParam

from app.core.config import Settings

RETRYABLE = {429, 500, 502, 503, 504}
MAX_RETRY_DELAY_SECONDS = 3.0
DEFAULT_RETRY_DELAY_SECONDS = 1.0
SAFE_CODE = re.compile(
    r"(?:LLM_(?:TIMEOUT|CONNECTION_ERROR|ERROR|EXHAUSTED|[1-5][0-9]{2})|EMPTY_RESPONSE)"
)
CONFIG_ERROR = "GROQ_API_KEY and GROQ_MODEL are required"
_HEADER_INLINE = re.compile(r"retry-after:\s*([0-9]+(?:\.[0-9]+)?)", re.IGNORECASE)


class LLMClient(Protocol):
    """Define the async completion contract used by narration and assistant services."""

    async def complete(self, system: str, user: str) -> str:
        """Return raw model text for a system and user prompt.

        Raises:
            RuntimeError: If the client is unavailable, retries fail, or output is empty.

        """
        ...


def _status(exc: Exception) -> int | None:
    value: object = getattr(exc, "status_code", None)
    return int(value) if isinstance(value, (int, str)) and str(value).isdigit() else None


def _retryable(exc: Exception) -> bool:
    return _status(exc) in RETRYABLE or isinstance(
        exc, (APITimeoutError, APIConnectionError, TimeoutError)
    )


def _messages(system: str, user: str) -> list[ChatCompletionMessageParam]:
    """Build Chat Completions messages for a strict JSON-mode request.

    Args:
        system: System instruction defining the generation contract.
        user: User prompt containing backend-derived facts.

    Returns:
        Ordered system and user message dictionaries.
    """
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def reason_code(exc: Exception) -> str:
    """Return a safe machine-readable reason code for a Groq or timeout exception."""
    if isinstance(exc, APITimeoutError):
        return "LLM_TIMEOUT"
    if isinstance(exc, APIConnectionError):
        return "LLM_CONNECTION_ERROR"
    if isinstance(exc, TimeoutError):
        return "LLM_TIMEOUT"
    status = _status(exc)
    if status is not None:
        return f"LLM_{status}"
    text = str(exc)
    return text if SAFE_CODE.fullmatch(text) else "LLM_ERROR"


def _header_value(headers: object) -> str | None:
    if headers is None:
        return None
    if isinstance(headers, dict):
        for name, value in headers.items():
            if str(name).lower() == "retry-after":
                return str(value)
        return None
    getter = getattr(headers, "get", None)
    if callable(getter):
        value = getter("retry-after")
        return str(value) if value is not None else None
    match = _HEADER_INLINE.search(str(headers))
    return match.group(1) if match else None


class GroqLLMClient:
    """No model is hardcoded: the operator supplies a verified GROQ_MODEL."""

    def __init__(self, config: Settings) -> None:
        """Configure a Groq client from operator-supplied settings.

        Raises:
            RuntimeError: If the API key or verified model name is missing.

        """
        if not config.groq_api_key or not config.groq_model:
            raise RuntimeError(CONFIG_ERROR)
        self.model = config.groq_model
        self.config = config
        self._client = AsyncGroq(
            api_key=config.groq_api_key,
            timeout=config.request_timeout_seconds,
            max_retries=0,
        )

    async def complete(self, system: str, user: str) -> str:
        """Return JSON-mode completion text with one bounded retry.

        Raises:
            RuntimeError: With a reason code for non-retryable or exhausted failures.

        """
        content: str | None = None
        for attempt in range(2):
            try:
                response = await self._client.chat.completions.create(
                    model=self.model,
                    messages=_messages(system, user),
                    response_format={"type": "json_object"},
                    temperature=0.1,
                    max_tokens=600,
                )
                content = response.choices[0].message.content
            except (GroqError, TimeoutError) as exc:
                if attempt == 0 and _retryable(exc):
                    delay = self._retry_delay(exc, self.config.request_timeout_seconds)
                    await asyncio.sleep(delay)
                    continue
                raise RuntimeError(reason_code(exc)) from None
            else:
                if not content:
                    raise RuntimeError("EMPTY_RESPONSE")
                return content
        raise RuntimeError("LLM_EXHAUSTED")

    @staticmethod
    def _status(exc: Exception) -> int | None:
        return _status(exc)

    @staticmethod
    def _retry_delay(exc: Exception, timeout: float = MAX_RETRY_DELAY_SECONDS) -> float:
        raw = _header_value(getattr(exc, "headers", None))
        try:
            delay = float(raw) if raw is not None else DEFAULT_RETRY_DELAY_SECONDS
        except ValueError:
            delay = DEFAULT_RETRY_DELAY_SECONDS
        return min(max(delay, 0.0), MAX_RETRY_DELAY_SECONDS, timeout)
