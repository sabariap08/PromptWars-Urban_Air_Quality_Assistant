"""Profile parsing endpoint: deterministic parse, fallback, and strict inputs."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient


def parse_body(**overrides: Any) -> dict[str, Any]:
    body = {
        "members": "m1 adult\n m2 child sensitive",
        "routines": "r1 m1 work_commute 60 09:00 07:00 11:00 car 8 flexible",
        "housing": (
            "ventilation=sometimes, gaps=yes, cooking_fuel=lpg, cooking_exhaust=yes, "
            "incense_or_coils=no, dry_sweeping=no, heating_type=none, purifier=yes, "
            "indoor_smoking=no"
        ),
        "location": "Delhi | 28.65, 77.23 | Asia/Kolkata",
    }
    body.update(overrides)
    return body


def test_profile_parse_returns_structured_profile(client: TestClient) -> None:
    response = client.post("/api/v1/profile/parse", json=parse_body())
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["mode"] == "parsed"
    assert body["reason_code"] is None
    profile = body["profile"]
    assert [member["id"] for member in profile["members"]] == ["m1", "m2"]
    assert profile["members"][1]["sensitive"] is True
    assert profile["routines"][0]["activity"] == "work_commute"
    assert profile["housing"]["cooking_fuel"] == "lpg"
    assert profile["location"]["timezone"] == "Asia/Kolkata"


def test_profile_parse_falls_back_when_input_cannot_be_inferred(client: TestClient) -> None:
    response = client.post(
        "/api/v1/profile/parse",
        json=parse_body(members="unstructured sentence", location="somewhere"),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["mode"] == "fallback"
    assert body["reason_code"] == "PARSE_INCOMPLETE"
    assert body["warnings"]
    assert len(body["profile"]["members"]) == 1
    assert body["profile"]["routines"] == []


def test_profile_parse_requires_all_four_fields(client: TestClient) -> None:
    response = client.post("/api/v1/profile/parse", json={"members": "m1 adult"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_profile_parse_is_deterministic(client: TestClient) -> None:
    first = client.post("/api/v1/profile/parse", json=parse_body())
    second = client.post("/api/v1/profile/parse", json=parse_body())
    assert first.json() == second.json()
