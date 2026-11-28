"""Demo startup recovery when MongoDB index creation fails."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app import main as app_main
from app.core.config import Settings


class FailingMongoClient:
    """Mongo client stub whose index creation always fails."""

    async def create_indexes(self) -> None:
        raise RuntimeError("MongoDB unavailable")


@pytest.fixture
def config() -> Settings:
    return Settings(app_env="demo", mongodb_uri="mongodb://localhost:27017")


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
