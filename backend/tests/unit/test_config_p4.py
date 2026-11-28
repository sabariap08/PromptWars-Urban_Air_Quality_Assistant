"""Production configuration validation and derived settings."""

from __future__ import annotations

import secrets

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_requires_all_secrets() -> None:
    with pytest.raises(ValidationError) as error:
        Settings(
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


def test_production_accepts_complete_secrets() -> None:
    config = Settings(
        app_env="production",
        groq_api_key="local-test-key",
        groq_model="local-test-model",
        mongodb_uri="mongodb://localhost:27017",
        community_hmac_secret=secrets.token_urlsafe(16),
    )
    assert config.ai_enabled is True
    assert config.mongo_enabled is True


def test_derived_lists_trim_and_drop_empty_values() -> None:
    config = Settings(
        allowed_origins=" https://a.example , ,https://b.example ",
        trusted_proxies="10.0.0.1, ,10.0.0.2",
    )
    assert config.origins == ["https://a.example", "https://b.example"]
    assert config.trusted_proxy_ips == ["10.0.0.1", "10.0.0.2"]
