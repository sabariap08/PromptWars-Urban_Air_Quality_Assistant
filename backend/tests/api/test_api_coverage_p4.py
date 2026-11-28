"""API coverage for replacement, simulation, and provider fallback paths."""

from __future__ import annotations

from typing import Any

import httpx
from fastapi.testclient import TestClient

from app.clients.open_meteo import GEOCODING_URL
from tests.conftest import household_body


def create_household(client: TestClient, **overrides: Any) -> dict[str, Any]:
    body = household_body()
    body.update(overrides)
    response = client.post("/api/v1/households", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def auth(household: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {household['token']}"}


def test_replace_household_updates_members(client: TestClient) -> None:
    household = create_household(client)
    body = household_body()
    body["members"][0]["age_band"] = "teen"
    response = client.put(
        f"/api/v1/households/{household['id']}", json=body, headers=auth(household)
    )
    assert response.status_code == 200, response.text
    assert response.json()["members"][0]["age_band"] == "teen"


def test_simulate_route_returns_mode_comparison(client: TestClient) -> None:
    household = create_household(client)
    response = client.post(
        f"/api/v1/households/{household['id']}/simulate",
        json={
            "routine_id": "r1",
            "option_a": "car",
            "option_b": "metro",
            "distance_km": 8,
        },
        headers=auth(household),
    )
    assert response.status_code == 200, response.text
    assert len(response.json()["modes"]) == 2


def test_location_provider_failure_returns_empty_demo_result(
    client: TestClient, mock_apis: Any
) -> None:
    mock_apis.get(GEOCODING_URL).mock(return_value=httpx.Response(500))
    response = client.get("/api/v1/locations/search?q=ProviderFailureP4")
    assert response.status_code == 200, response.text
    assert response.json() == []
