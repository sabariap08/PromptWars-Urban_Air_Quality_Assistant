"""API-visible timezone labels and routine-grounded commute recommendations."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

from tests.conftest import household_body


def create_household(client: TestClient, **overrides: Any) -> dict[str, Any]:
    body = household_body()
    for key, value in overrides.items():
        if key == "routines":
            body["routines"] = value
        elif key == "location":
            body["location"] = value
        else:
            body[key] = value
    response = client.post("/api/v1/households", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def auth(household: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {household['token']}"}


def test_forecast_timezone_default_override_and_validation(client: TestClient) -> None:
    defaulted = client.get("/api/v1/air/forecast?lat=28.6&lon=77.2").json()
    assert defaulted["timezone"] == "Asia/Kolkata"
    assert defaulted["timezone_defaulted"] is True
    assert "IST" in defaulted["aqi"]["window_label"]
    assert all("+05:30" in hour["timestamp"] for hour in defaulted["hours"])

    explicit = client.get("/api/v1/air/forecast?lat=28.6&lon=77.2&timezone=America/New_York").json()
    assert explicit["timezone"] == "America/New_York"
    assert explicit["timezone_defaulted"] is False
    assert all("+05:30" not in hour["timestamp"] for hour in explicit["hours"])

    bad = client.get("/api/v1/air/forecast?lat=28.6&lon=77.2&timezone=Not/AZone")
    assert bad.status_code == 422


def test_household_timezone_default_persist_and_validation(client: TestClient) -> None:
    defaulted = create_household(client)
    assert defaulted["location"]["timezone"] == "Asia/Kolkata"
    assert defaulted["timezone_defaulted"] is True

    explicit = create_household(
        client,
        location={
            "display_name": "Delhi",
            "lat": 28.65,
            "lon": 77.23,
            "timezone": "Asia/Kolkata",
        },
    )
    assert explicit["timezone_defaulted"] is False

    body = household_body()
    body["location"]["timezone"] = "Not/AZone"
    assert client.post("/api/v1/households", json=body).status_code == 422


def commute_routine(routine_id: str, mode: str) -> dict[str, Any]:
    return {
        "id": routine_id,
        "member_id": "m1",
        "activity": "work_commute",
        "duration_min": 60,
        "usual_start": "09:00",
        "window_start": "07:00",
        "window_end": "11:00",
        "mode": mode,
        "distance_km": 8,
        "flexible": True,
    }


def test_commute_recommendations_differ_by_current_mode_and_co2e(client: TestClient) -> None:
    plans = []
    for routine_id, mode in (("car-r1", "car"), ("metro-r1", "metro")):
        household = create_household(client, routines=[commute_routine(routine_id, mode)])
        response = client.post(
            f"/api/v1/households/{household['id']}/plan", json={}, headers=auth(household)
        )
        assert response.status_code == 200, response.text
        plans.append(response.json())

    car_items = [item for item in plans[0]["recommendations"] if item["kind"] == "commute"]
    metro_items = [item for item in plans[1]["recommendations"] if item["kind"] == "commute"]
    assert len(car_items) == 1 and len(metro_items) == 1
    assert car_items[0]["item_id"] != metro_items[0]["item_id"]
    assert car_items[0]["facts"]["current_mode"] == "car"
    assert metro_items[0]["facts"]["current_mode"] == "metro"
    assert car_items[0]["impact"]["co2e_g"]["low"] > 0
    assert metro_items[0]["impact"]["co2e_g"]["high"] == 0
    assert "no" in metro_items[0]["facts"]["co2e_note"].lower()
    for plan in plans:
        ranks = [item["rank"] for item in plan["recommendations"]]
        assert ranks == list(range(1, len(ranks) + 1))
        ids = [item["item_id"] for item in plan["recommendations"]]
        assert len(ids) == len(set(ids))
