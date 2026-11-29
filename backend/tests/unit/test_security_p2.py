"""P2-13: URL-safe household tokens and trusted-proxy-aware rate limiting."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from starlette.requests import Request
from starlette.responses import Response

from app.api.deps import Services
from app.core.errors import ApiError
from app.core.http import SlidingWindowLimitMiddleware
from app.core.rate_limit import enforce_llm_limit
from app.core.security import hash_token, new_token, verify_token
from app.schemas.api import PledgeRequest
from tests.conftest import household_body
from tests.settings_factory import make_settings

TOKEN_PATTERN = r"[A-Za-z0-9_-]{43}"


def make_request(peer: str, forwarded: str | None = None) -> Request:
    headers = {"x-forwarded-for": forwarded} if forwarded is not None else {}
    scope: dict[str, Any] = {
        "type": "http",
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": "/",
        "raw_path": b"/",
        "query_string": b"",
        "headers": [(name.encode(), value.encode()) for name, value in headers.items()],
        "client": (peer, 12345),
        "server": ("testserver", 80),
        "root_path": "",
    }
    return Request(scope)


async def noop_app(scope: dict[str, Any], receive: Any, send: Any) -> None:
    del scope, receive
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


async def allow(request: Request) -> Response:
    del request
    return Response("ok")


def limiter(
    limit: int = 1, trusted: list[str] | None = None, max_entries: int = 10000
) -> SlidingWindowLimitMiddleware:
    return SlidingWindowLimitMiddleware(
        noop_app, limit=limit, trusted_proxies=trusted, max_entries=max_entries
    )


def test_new_token_is_urlsafe_random_and_verifiable() -> None:
    token = new_token()
    assert re.fullmatch(TOKEN_PATTERN, token)
    assert "=" not in token
    digest = hash_token(token)
    assert digest == hashlib.sha256(token.encode("utf-8")).hexdigest()
    assert digest != token
    assert verify_token(token, digest)
    assert not verify_token(token + "x", digest)


@pytest.mark.parametrize("community_code", ["$ne", "a.b", "bad$code"])
def test_pledge_request_rejects_operator_like_community_codes(community_code: str) -> None:
    with pytest.raises(ValidationError):
        PledgeRequest(community_code=community_code, action_id="IN-VENT-001")


@pytest.mark.asyncio
async def test_household_storage_contains_only_token_hash(
    client: TestClient, services: Services
) -> None:
    response = client.post("/api/v1/households", json=household_body())
    assert response.status_code == 201
    token = response.json()["token"]
    assert re.fullmatch(TOKEN_PATTERN, token)
    stored = await services.repositories.households.get(response.json()["id"])
    assert stored is not None
    assert stored["token_hash"] == hash_token(token)
    assert token not in stored.values()


@pytest.mark.asyncio
async def test_trusted_proxy_uses_forwarded_client_ip() -> None:
    middleware = limiter(limit=1, trusted=["10.0.0.1"])
    first = await middleware.dispatch(make_request("10.0.0.1", "203.0.113.9"), allow)
    repeat = await middleware.dispatch(make_request("10.0.0.1", "203.0.113.9"), allow)
    other_client = await middleware.dispatch(make_request("10.0.0.1", "203.0.113.10"), allow)
    assert (first.status_code, repeat.status_code, other_client.status_code) == (200, 429, 200)


@pytest.mark.asyncio
async def test_llm_limit_uses_trusted_forwarded_client_ip() -> None:
    config = make_settings(llm_rate_limit_per_minute=1, trusted_proxies="10.0.0.1")
    app = SimpleNamespace(state=SimpleNamespace(config=config))

    def request_for(forwarded: str) -> Request:
        request = make_request("10.0.0.1", forwarded)
        request.scope["app"] = app
        return request

    await enforce_llm_limit(request_for("203.0.113.9"))
    with pytest.raises(ApiError) as limited:
        await enforce_llm_limit(request_for("203.0.113.9"))
    assert limited.value.code == "RATE_LIMITED"
    await enforce_llm_limit(request_for("203.0.113.10"))


@pytest.mark.asyncio
async def test_llm_day_limit_blocks_before_minute_limit() -> None:
    config = make_settings(
        llm_rate_limit_per_minute=10, llm_rate_limit_per_day=2, trusted_proxies="10.0.0.1"
    )
    app = SimpleNamespace(state=SimpleNamespace(config=config))
    request = make_request("10.0.0.1", "203.0.113.9")
    request.scope["app"] = app

    await enforce_llm_limit(request)
    await enforce_llm_limit(request)
    with pytest.raises(ApiError) as limited:
        await enforce_llm_limit(request)
    assert limited.value.code == "RATE_LIMITED"


@pytest.mark.asyncio
async def test_untrusted_proxy_uses_immediate_peer_ip() -> None:
    middleware = limiter(limit=1, trusted=["10.0.0.1"])
    first = await middleware.dispatch(make_request("10.0.0.2", "203.0.113.9"), allow)
    second = await middleware.dispatch(make_request("10.0.0.2", "203.0.113.10"), allow)
    assert (first.status_code, second.status_code) == (200, 429)


@pytest.mark.asyncio
async def test_forwarded_header_is_ignored_without_trusted_proxies() -> None:
    middleware = limiter(limit=1, trusted=[])
    first = await middleware.dispatch(make_request("10.0.0.1", "203.0.113.9"), allow)
    second = await middleware.dispatch(make_request("10.0.0.1", "203.0.113.10"), allow)
    assert (first.status_code, second.status_code) == (200, 429)


@pytest.mark.asyncio
async def test_hit_dictionary_is_bounded() -> None:
    middleware = limiter(limit=10, trusted=[], max_entries=2)
    for peer in ("1.1.1.1", "2.2.2.2", "3.3.3.3"):
        response = await middleware.dispatch(make_request(peer), allow)
        assert response.status_code == 200
    assert len(middleware._hits) == 2


def test_trusted_proxy_setting_is_configurable() -> None:
    config = make_settings(trusted_proxies="10.0.0.1, 10.0.0.2")
    assert config.trusted_proxy_ips == ["10.0.0.1", "10.0.0.2"]


def test_env_example_documents_trusted_proxies() -> None:
    path = Path(__file__).resolve().parents[3] / ".env.example"
    assert "TRUSTED_PROXIES=" in path.read_text(encoding="utf-8")
