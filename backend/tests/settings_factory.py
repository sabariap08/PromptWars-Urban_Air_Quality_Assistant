"""Hermetic settings helpers for tests."""

from __future__ import annotations

from app.core.config import Settings

APP_ENV_VARS = (
    "APP_ENV",
    "ALLOWED_ORIGINS",
    "GROQ_API_KEY",
    "GROQ_MODEL",
    "MONGODB_URI",
    "MONGODB_DB",
    "MONGODB_DB_NAME",
    "MONGODB_SERVER_SELECTION_TIMEOUT_MS",
    "MONGODB_CONNECT_TIMEOUT_MS",
    "COMMUNITY_HMAC_SECRET",
    "K_ANONYMITY_THRESHOLD",
    "FORECAST_TTL_SECONDS",
    "NARRATION_TTL_SECONDS",
    "RATE_LIMIT_PER_MINUTE",
    "TRUSTED_PROXIES",
    "LLM_RATE_LIMIT_PER_MINUTE",
    "LLM_RATE_LIMIT_PER_DAY",
    "MEMORY_REPO_MAX_ENTRIES",
    "REQUEST_TIMEOUT_SECONDS",
    "PLAN_TIME_BUDGET_SECONDS",
    "MIN_COMPLETENESS",
    "MIN_IMPROVEMENT",
)


def make_settings(**overrides: object) -> Settings:
    """Build test settings without reading .env or ambient variables."""
    values: dict[str, object] = {"app_env": "demo"}
    values.update(overrides)
    return Settings(_env_file=None, **values)
