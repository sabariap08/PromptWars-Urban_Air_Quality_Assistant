"""Transient LLM errors must not be cached; SDK retries stay bounded and safe."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from groq import APIConnectionError, APIStatusError, APITimeoutError

from app.core.cache import stable_hash
from app.repositories.in_memory import MemoryNarrations
from app.services.llm.groq_client import GroqLLMClient, reason_code
from app.services.llm.narrator import NarrationService
from app.services.llm.prompts import PROMPT_VERSION
from tests.settings_factory import make_settings
from tests.unit.test_llm import BUNDLE, VALID, FakeClient

SECRET = "gsk_SECRET_SHOULD_NOT_LEAK"
REQUEST = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")


class FakeSDK:
    def __init__(self, *errors: Exception) -> None:
        self.errors = list(errors)
        self.calls = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **kwargs: Any) -> SimpleNamespace:
        del kwargs
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=VALID))])


def make_client(
    monkeypatch: pytest.MonkeyPatch, sdk: FakeSDK, timeout: float = 15.0
) -> tuple[GroqLLMClient, dict[str, Any]]:
    seen: dict[str, Any] = {}

    def fake_groq(**kwargs: Any) -> FakeSDK:
        seen.update(kwargs)
        return sdk

    monkeypatch.setattr("app.services.llm.groq_client.AsyncGroq", fake_groq)
    config = make_settings(
        app_env="demo",
        groq_api_key=SECRET,
        groq_model="test-model",
        request_timeout_seconds=timeout,
    )
    return GroqLLMClient(config), seen


def capture_sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    delays: list[float] = []

    async def fake_sleep(delay: float) -> None:
        delays.append(delay)

    monkeypatch.setattr("app.services.llm.groq_client.asyncio.sleep", fake_sleep)
    return delays


def rate_limit(headers: Any) -> APIStatusError:
    response = httpx.Response(429, headers={}, request=REQUEST)
    error = APIStatusError("rate limited", response=response, body=None)
    error.headers = headers
    return error


def test_reason_code_ignores_unrecognized_uppercase_text() -> None:
    assert reason_code(RuntimeError("CUSTOM_CODE")) == "LLM_ERROR"


def narrations_key() -> str:
    return stable_hash(
        {
            "bundle": BUNDLE.model_dump(mode="json"),
            "model": None,
            "prompt_version": PROMPT_VERSION,
        }
    )


@pytest.mark.asyncio
async def test_transient_failure_is_not_cached_and_retry_succeeds() -> None:
    repository = MemoryNarrations()
    client = FakeClient(RuntimeError("LLM_429"), VALID)
    narrator = NarrationService(repository, make_settings(app_env="demo"), client)

    _, first_mode, first_reason = await narrator.narrate(BUNDLE)
    assert (first_mode, first_reason) == ("fallback", "LLM_429")
    assert await repository.get(narrations_key()) is None

    _, second_mode, second_reason = await narrator.narrate(BUNDLE)
    assert (second_mode, second_reason) == ("ai", None)
    _, third_mode, _ = await narrator.narrate(BUNDLE)
    assert third_mode == "ai"
    assert client.calls == 2


@pytest.mark.asyncio
async def test_direct_sdk_timeout_falls_back_without_caching() -> None:
    repository = MemoryNarrations()
    client = FakeClient(APITimeoutError(request=REQUEST), VALID)
    narrator = NarrationService(repository, make_settings(app_env="demo"), client)

    _, first_mode, first_reason = await narrator.narrate(BUNDLE)
    assert (first_mode, first_reason) == ("fallback", "LLM_TIMEOUT")
    assert await repository.get(narrations_key()) is None
    _, second_mode, _ = await narrator.narrate(BUNDLE)
    assert second_mode == "ai"


@pytest.mark.asyncio
async def test_invalid_output_is_not_cached() -> None:
    repository = MemoryNarrations()
    client = FakeClient("not json", VALID)
    narrator = NarrationService(repository, make_settings(app_env="demo"), client)

    _, first_mode, first_reason = await narrator.narrate(BUNDLE)
    assert first_mode == "fallback" and first_reason == "INVALID_JSON"
    assert await repository.get(narrations_key()) is None
    _, second_mode, _ = await narrator.narrate(BUNDLE)
    assert second_mode == "ai"


@pytest.mark.asyncio
async def test_narration_reason_never_leaks_secrets() -> None:
    narrator = NarrationService(
        MemoryNarrations(),
        make_settings(app_env="demo"),
        FakeClient(RuntimeError(f"Bearer {SECRET}")),
    )
    _, mode, reason = await narrator.narrate(BUNDLE)
    assert mode == "fallback"
    assert reason == "LLM_ERROR"
    assert SECRET not in str(reason)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("headers", "timeout", "expected"),
    [
        ({"Retry-After": "60"}, 15.0, 3.0),
        (httpx.Headers({"retry-after": "60"}), 15.0, 3.0),
        ({"Retry-After": "60"}, 2.0, 2.0),
    ],
)
async def test_429_retry_delay_is_capped_by_three_seconds_and_timeout(
    monkeypatch: pytest.MonkeyPatch, headers: Any, timeout: float, expected: float
) -> None:
    delays = capture_sleeps(monkeypatch)
    sdk = FakeSDK(rate_limit(headers))
    client, seen = make_client(monkeypatch, sdk, timeout)

    assert await client.complete("system", "user") == VALID
    assert sdk.calls == 2
    assert delays == [expected]
    assert seen["timeout"] == timeout
    assert seen["max_retries"] == 0


@pytest.mark.asyncio
async def test_sdk_timeout_is_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    delays = capture_sleeps(monkeypatch)
    sdk = FakeSDK(APITimeoutError(request=REQUEST))
    client, _ = make_client(monkeypatch, sdk)

    assert await client.complete("system", "user") == VALID
    assert sdk.calls == 2
    assert delays == [1.0]


@pytest.mark.asyncio
async def test_connection_error_is_wrapped_without_secret(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    capture_sleeps(monkeypatch)
    sdk = FakeSDK(APIConnectionError(request=REQUEST), APIConnectionError(request=REQUEST))
    client, _ = make_client(monkeypatch, sdk)

    with pytest.raises(RuntimeError) as exc:
        await client.complete("system", "user")
    assert str(exc.value) == "LLM_CONNECTION_ERROR"
    assert SECRET not in str(exc.value)
    assert sdk.calls == 2


@pytest.mark.asyncio
async def test_programming_error_is_not_wrapped(monkeypatch: pytest.MonkeyPatch) -> None:
    sdk = FakeSDK(ValueError("programming error"))
    client, _ = make_client(monkeypatch, sdk)

    with pytest.raises(ValueError, match="programming error"):
        await client.complete("system", "user")
