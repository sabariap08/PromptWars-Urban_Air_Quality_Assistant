"""Runtime configuration. Secrets are read only on the server."""

from __future__ import annotations

import secrets
from functools import cached_property
from typing import Literal

from pydantic import Field, ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_ALLOWED_ORIGINS = (
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173"
)
PLACEHOLDER_PREFIXES = (
    "changeme",
    "change-me",
    "placeholder",
    "replace",
    "your-",
    "your_",
    "local-test-",
)


def _placeholder(value: str | None) -> bool:
    """Return whether a required secret is missing or obviously not operator-supplied."""
    if not value:
        return True
    normalized = value.strip().lower()
    return normalized.startswith(PLACEHOLDER_PREFIXES) or normalized in {"test", "dummy", "example"}


def _production_missing(config: Settings) -> list[str]:
    """Return required production settings that are absent or unsafe."""
    missing = [
        name
        for name, value in (
            ("GROQ_API_KEY", config.groq_api_key),
            ("GROQ_MODEL", config.groq_model),
            ("MONGODB_URI", config.mongodb_uri),
            ("COMMUNITY_HMAC_SECRET", config.community_hmac_secret),
        )
        if _placeholder(value)
    ]
    if "allowed_origins" not in config.model_fields_set or not config.origins:
        missing.append("ALLOWED_ORIGINS")
    if "*" in config.origins:
        missing.append("ALLOWED_ORIGINS")
    return missing


class Settings(BaseSettings):
    """Application settings loaded from environment variables or a local .env file."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    app_env: Literal["demo", "production"] = "production"
    allowed_origins: str = DEFAULT_ALLOWED_ORIGINS
    groq_api_key: str | None = None
    groq_model: str | None = None
    mongodb_uri: str | None = None
    mongodb_db: str = "urban_air"
    mongodb_server_selection_timeout_ms: int = Field(default=5000, ge=100)
    mongodb_connect_timeout_ms: int = Field(default=5000, ge=100)
    community_hmac_secret: str | None = None
    k_anonymity_threshold: int = Field(default=5, ge=2)
    forecast_ttl_seconds: int = Field(default=7200, ge=60)
    narration_ttl_seconds: int = Field(default=21600, ge=60)
    rate_limit_per_minute: int = Field(default=300, ge=1)
    trusted_proxies: str = ""
    llm_rate_limit_per_minute: int = Field(default=8, ge=1)
    llm_rate_limit_per_day: int = Field(default=500, ge=1)
    memory_repo_max_entries: int = Field(default=1000, ge=1)
    request_timeout_seconds: float = Field(default=15.0, ge=1.0)
    plan_time_budget_seconds: float = Field(default=30.0, ge=1.0, le=45.0)
    min_completeness: float = Field(default=0.7, ge=0.0, le=1.0)
    min_improvement: float = Field(default=0.15, ge=0.0)

    @model_validator(mode="after")
    def require_production_secrets(self) -> Settings:
        """Reject production settings that omit secrets or explicit CORS origins.

        Raises:
            ValueError: If production mode lacks required settings or uses a wildcard origin.

        """
        if self.app_env == "production":
            missing = _production_missing(self)
            if missing:
                raise ValueError(
                    "Production mode requires: "
                    + ", ".join(missing)
                    + ". Use APP_ENV=demo otherwise."
                )
        return self

    @property
    def origins(self) -> list[str]:
        """Return the trimmed list of configured CORS origins."""
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def trusted_proxy_ips(self) -> list[str]:
        """Return the trimmed list of proxies trusted to forward client addresses."""
        return [peer.strip() for peer in self.trusted_proxies.split(",") if peer.strip()]

    @property
    def ai_enabled(self) -> bool:
        """Return whether both a Groq key and model are configured."""
        return bool(self.groq_api_key and self.groq_model)

    @property
    def mongo_enabled(self) -> bool:
        """Return whether a MongoDB URI is configured."""
        return bool(self.mongodb_uri)

    @cached_property
    def community_secret(self) -> str:
        """Return the configured secret, or an ephemeral one for demo mode."""
        return self.community_hmac_secret or secrets.token_hex(32)


try:
    settings = Settings()
except ValidationError:
    settings = Settings.model_construct()
