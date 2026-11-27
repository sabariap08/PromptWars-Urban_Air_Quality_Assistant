"""Runtime configuration. Secrets are read only on the server."""

from __future__ import annotations

import secrets
from functools import cached_property
from typing import Literal

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or a local .env file."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    app_env: Literal["demo", "production"] = "demo"
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    groq_api_key: str | None = None
    groq_model: str | None = None
    mongodb_uri: str | None = None
    mongodb_db: str = Field(
        default="urban_air_assistant",
        validation_alias=AliasChoices("MONGODB_DB", "MONGODB_DB_NAME"),
    )
    community_hmac_secret: str | None = None
    k_anonymity_threshold: int = Field(default=5, ge=2)
    forecast_ttl_seconds: int = Field(default=7200, ge=60)
    narration_ttl_seconds: int = Field(default=21600, ge=60)
    rate_limit_per_minute: int = Field(default=300, ge=1)
    trusted_proxies: str = ""
    llm_rate_limit_per_minute: int = Field(default=8, ge=1)
    memory_repo_max_entries: int = Field(default=1000, ge=1)
    request_timeout_seconds: float = Field(default=15.0, ge=1.0)
    min_completeness: float = Field(default=0.7, ge=0.0, le=1.0)
    min_improvement: float = Field(default=0.15, ge=0.0)
    openaq_api_key: str | None = None

    @model_validator(mode="after")
    def require_production_secrets(self) -> Settings:
        if self.app_env == "production":
            missing = [
                name
                for name, value in (
                    ("GROQ_API_KEY", self.groq_api_key),
                    ("GROQ_MODEL", self.groq_model),
                    ("MONGODB_URI", self.mongodb_uri),
                    ("COMMUNITY_HMAC_SECRET", self.community_hmac_secret),
                )
                if not value
            ]
            if missing:
                raise ValueError(
                    "Production mode requires: "
                    + ", ".join(missing)
                    + ". Use APP_ENV=demo otherwise."
                )
        return self

    @property
    def origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def trusted_proxy_ips(self) -> list[str]:
        return [peer.strip() for peer in self.trusted_proxies.split(",") if peer.strip()]

    @property
    def ai_enabled(self) -> bool:
        return bool(self.groq_api_key and self.groq_model)

    @property
    def mongo_enabled(self) -> bool:
        return bool(self.mongodb_uri)

    @cached_property
    def community_secret(self) -> str:
        """Return the configured secret, or an ephemeral one for demo mode."""
        return self.community_hmac_secret or secrets.token_hex(32)


settings = Settings()
