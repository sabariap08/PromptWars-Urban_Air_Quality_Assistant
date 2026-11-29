from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

os.environ.setdefault("APP_ENV", "demo")

import httpx
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.air_quality import sample_payload

FIXED_NOW = datetime(2026, 11, 27, 10, 0, tzinfo=UTC)
ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "frontend" / "src" / "test" / "fixtures" / "air_forecast.json"


def build_client() -> httpx.AsyncClient:
    sample = sample_payload(28.6, 77.2, "Asia/Kolkata", FIXED_NOW)

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "air-quality-api" in url:
            return httpx.Response(200, json=sample["air"])
        if "api.open-meteo.com/v1/forecast" in url:
            return httpx.Response(200, json=sample["weather"])
        return httpx.Response(404, json={"error": "unexpected URL"})

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def main() -> None:
    app = create_app()
    with TestClient(app) as client:
        services = app.state.services
        original = services.air.get_forecast

        async def fixed_now(
            lat: float, lon: float, timezone: str | None = None, now: datetime | None = None
        ) -> dict[str, Any]:
            return await original(lat, lon, timezone, FIXED_NOW)

        services.air.client = build_client()
        services.air.get_forecast = fixed_now
        response = client.get(
            "/api/v1/air/forecast",
            params={"lat": 28.6, "lon": 77.2, "timezone": "Asia/Kolkata"},
        )
        response.raise_for_status()
        fixture = {
            "x-generated": "Regenerate with python -m scripts.dump_air_fixture; do not edit.",
            **response.json(),
        }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(fixture, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT)} ({len(fixture['hours'])} hours)")


if __name__ == "__main__":
    main()
