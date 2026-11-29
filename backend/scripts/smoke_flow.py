from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from typing import Any

import httpx
from fastapi.testclient import TestClient

from tests.env_names import APP_ENV_VARS

for _name in APP_ENV_VARS:
    os.environ.pop(_name, None)
os.environ["APP_ENV"] = "demo"

from app.main import create_app
from app.services.air_quality import sample_payload

FIXED_NOW = datetime(2026, 11, 27, 10, 0, tzinfo=UTC)
HOUSEHOLD = {
    "location": {"display_name": "Delhi", "lat": 28.6, "lon": 77.2, "timezone": "Asia/Kolkata"},
    "members": [
        {"id": "adult-1", "age_band": "adult", "sensitive": False},
        {"id": "child-1", "age_band": "child", "sensitive": False},
    ],
    "routines": [
        {
            "id": "school-1",
            "member_id": "child-1",
            "activity": "school_commute",
            "duration_min": 30,
            "usual_start": "08:00",
            "window_start": "07:00",
            "window_end": "10:00",
            "mode": "two_wheeler",
            "distance_km": 14,
            "flexible": True,
        },
        {
            "id": "work-1",
            "member_id": "adult-1",
            "activity": "work_commute",
            "duration_min": 45,
            "usual_start": "09:00",
            "window_start": "07:00",
            "window_end": "11:00",
            "mode": "metro",
            "distance_km": 2,
            "flexible": True,
        },
    ],
    "housing": {
        "ventilation": "sometimes",
        "gaps": True,
        "cooking_fuel": "lpg",
        "cooking_exhaust": False,
        "incense_or_coils": True,
        "dry_sweeping": False,
        "heating_type": "none",
        "purifier": False,
        "indoor_smoking": False,
    },
    "community_code": "Green4U",
}


def transport() -> httpx.AsyncClient:
    sample = sample_payload(28.6, 77.2, "Asia/Kolkata", FIXED_NOW)
    geocoding = {
        "results": [
            {
                "id": 1261481,
                "name": "Delhi",
                "latitude": 28.6,
                "longitude": 77.2,
                "country": "India",
                "admin1": "Delhi",
                "timezone": "Asia/Kolkata",
            }
        ]
    }

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "air-quality-api" in url:
            return httpx.Response(200, json=sample["air"])
        if "api.open-meteo.com/v1/forecast" in url:
            return httpx.Response(200, json=sample["weather"])
        if "geocoding-api" in url:
            return httpx.Response(200, json=geocoding)
        return httpx.Response(404, json={"error": "unexpected URL"})

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def summary(response: httpx.Response) -> dict[str, Any]:
    payload = response.json()
    if response.status_code >= 400:
        return {"status": response.status_code, "error": payload}
    if isinstance(payload, dict):
        return {
            "status": response.status_code,
            "keys": sorted(payload.keys()),
        }
    return {"status": response.status_code, "count": len(payload)}


def main() -> None:
    app = create_app()
    with TestClient(app) as client:
        services = app.state.services
        original = services.air.get_forecast

        async def fixed_now(
            lat: float, lon: float, timezone: str | None = None, now: datetime | None = None
        ) -> dict[str, Any]:
            return await original(lat, lon, timezone, FIXED_NOW)

        services.air.client = transport()
        services.http_client = transport()
        services.air.get_forecast = fixed_now

        results: dict[str, Any] = {}
        results["health"] = summary(client.get("/api/v1/health"))
        results["status"] = summary(client.get("/api/v1/status"))
        results["locations"] = summary(
            client.get("/api/v1/locations/search", params={"q": "Delhi"})
        )
        created = client.post("/api/v1/households", json=HOUSEHOLD)
        created.raise_for_status()
        household = created.json()
        token = household["token"]
        headers = {"Authorization": f"Bearer {token}"}
        household_id = household["id"]
        results["create_household"] = summary(created)
        results["get_household"] = summary(
            client.get(f"/api/v1/households/{household_id}", headers=headers)
        )
        results["forecast"] = summary(
            client.get(
                "/api/v1/air/forecast",
                params={"lat": 28.6, "lon": 77.2, "timezone": "Asia/Kolkata"},
            )
        )
        planned = client.post(f"/api/v1/households/{household_id}/plan", headers=headers, json={})
        planned.raise_for_status()
        plan = planned.json()
        results["plan"] = {
            **summary(planned),
            "aqi_window": plan["aqi"]["window_label"],
            "recommendations": len(plan["recommendations"]),
            "kinds": sorted({item["kind"] for item in plan["recommendations"]}),
            "narration_mode": plan["narration"]["mode"],
        }
        results["simulate"] = summary(
            client.post(
                f"/api/v1/households/{household_id}/simulate",
                headers=headers,
                json={
                    "routine_id": "school-1",
                    "option_a": "two_wheeler",
                    "option_b": "bus",
                    "distance_km": 14,
                },
            )
        )
        results["indoor"] = summary(
            client.post(
                "/api/v1/indoor/audit",
                json={
                    "housing": HOUSEHOLD["housing"],
                    "lat": 28.6,
                    "lon": 77.2,
                    "timezone": "Asia/Kolkata",
                },
            )
        )
        asked = client.post(
            f"/api/v1/households/{household_id}/ask",
            headers=headers,
            json={"question": "Why walk instead of driving?"},
        )
        results["ask"] = {**summary(asked), "mode": asked.json().get("mode")}
        pledge = client.post(
            f"/api/v1/households/{household_id}/pledges",
            headers=headers,
            json={"community_code": "Green4U", "action_id": "IN-COOK-001"},
        )
        results["pledge"] = {**summary(pledge), "recorded": pledge.json().get("recorded")}
        results["community"] = summary(client.get("/api/v1/community/Green4U/summary"))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
