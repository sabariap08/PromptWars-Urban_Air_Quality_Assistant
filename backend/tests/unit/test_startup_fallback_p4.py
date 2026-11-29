"""Demo startup recovery when MongoDB index creation fails."""

from __future__ import annotations

import secrets
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app import main as app_main
from app.core.config import Settings
from tests.settings_factory import make_settings


class FailingMongoClient:
    """Mongo client stub whose index creation always fails."""

    def __init__(self) -> None:
        self.closed = False

    async def create_indexes(self) -> None:
        raise RuntimeError("MongoDB unavailable")

    async def close(self) -> None:
        self.closed = True


@pytest.fixture
def config() -> Settings:
    return make_settings(mongodb_uri="mongodb://localhost:27017")


@pytest.fixture
def services(config: Settings) -> list[Any]:
    failing = SimpleNamespace(mongo_client=FailingMongoClient(), http_client=httpx.AsyncClient())
    fallback = SimpleNamespace(mongo_client=None, http_client=httpx.AsyncClient())
    return [failing, fallback]


def test_demo_startup_falls_back_when_index_creation_fails(
    monkeypatch: pytest.MonkeyPatch, config: Settings, services: list[Any]
) -> None:
    calls = iter(services)
    monkeypatch.setattr(app_main, "create_services", lambda _: next(calls))
    app = app_main.create_app(config)
    with TestClient(app):
        assert app.state.startup_warning == (
            "MongoDB unavailable; using in-memory demo repositories"
        )
        assert app.state.services is services[1]
        assert services[0].mongo_client.closed is True
        assert services[0].http_client.is_closed is True


def test_production_startup_closes_resources_when_index_creation_fails(
    monkeypatch: pytest.MonkeyPatch, services: list[Any]
) -> None:
    calls = iter(services)
    monkeypatch.setattr(app_main, "create_services", lambda _: next(calls))
    config = make_settings(
        app_env="production",
        allowed_origins="https://app.example",
        groq_api_key=secrets.token_urlsafe(24),
        groq_model="llama-3.1-8b-instant",
        mongodb_uri="mongodb://localhost:27017",
        community_hmac_secret=secrets.token_urlsafe(16),
    )
    app = app_main.create_app(config)
    with pytest.raises(RuntimeError, match="MongoDB indexes") as startup_error, TestClient(app):
        pass
    assert str(startup_error.value) == app_main.MONGO_INDEX_ERROR
    assert services[0].mongo_client.closed is True
    assert services[0].http_client.is_closed is True
