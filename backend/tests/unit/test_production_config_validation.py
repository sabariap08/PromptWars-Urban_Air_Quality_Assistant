"""Production configuration validation and derived settings."""

from __future__ import annotations

import secrets

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from tests.settings_factory import make_settings


def test_production_requires_all_secrets() -> None:
    with pytest.raises(ValidationError) as error:
        make_settings(
            app_env="production",
            groq_api_key=None,
            groq_model=None,
            mongodb_uri=None,
            community_hmac_secret=None,
        )
    message = str(error.value)
    assert "GROQ_API_KEY" in message
    assert "MONGODB_URI" in message
    assert "COMMUNITY_HMAC_SECRET" in message


def test_production_rejects_placeholder_secrets() -> None:
    with pytest.raises(ValidationError) as error:
        make_settings(
            app_env="production",
            allowed_origins="https://app.example",
            groq_api_key="local-test-key",
            groq_model="local-test-model",
            mongodb_uri="mongodb://localhost:27017",
            community_hmac_secret="place" + "holder",
        )
    message = str(error.value)
    assert "GROQ_API_KEY" in message
    assert "GROQ_MODEL" in message
    assert "COMMUNITY_HMAC_SECRET" in message


def test_production_accepts_complete_secrets() -> None:
    config = make_settings(
        app_env="production",
        allowed_origins="https://app.example",
        groq_api_key=secrets.token_urlsafe(24),
        groq_model="llama-3.1-8b-instant",
        mongodb_uri="mongodb://localhost:27017",
        community_hmac_secret=secrets.token_urlsafe(16),
    )
    assert config.ai_enabled is True
    assert config.mongo_enabled is True


def test_production_requires_explicit_allowed_origins() -> None:
    with pytest.raises(ValidationError) as error:
        make_settings(
            app_env="production",
            groq_api_key="local-test-key",
            groq_model="local-test-model",
            mongodb_uri="mongodb://localhost:27017",
            community_hmac_secret=secrets.token_urlsafe(16),
        )
    assert "ALLOWED_ORIGINS" in str(error.value)


def test_default_is_production_safe() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_demo_defaults_include_preview_origins() -> None:
    config = make_settings()
    assert config.origins == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]


def test_mongo_timeouts_are_configurable() -> None:
    config = make_settings(
        mongodb_server_selection_timeout_ms=9000,
        mongodb_connect_timeout_ms=8000,
    )
    assert config.mongodb_server_selection_timeout_ms == 9000
    assert config.mongodb_connect_timeout_ms == 8000


def test_derived_lists_trim_and_drop_empty_values() -> None:
    config = make_settings(
        allowed_origins=" https://a.example , ,https://b.example ",
        trusted_proxies="10.0.0.1, ,10.0.0.2",
    )
    assert config.origins == ["https://a.example", "https://b.example"]
    assert config.trusted_proxy_ips == ["10.0.0.1", "10.0.0.2"]
