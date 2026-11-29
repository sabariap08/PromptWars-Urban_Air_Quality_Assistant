"""Hermetic settings helpers for tests."""

from __future__ import annotations

from app.core.config import Settings


def make_settings(**overrides: object) -> Settings:
    """Build test settings without reading .env or ambient variables."""
    values: dict[str, object] = {"app_env": "demo"}
    values.update(overrides)
    return Settings(_env_file=None, **values)
