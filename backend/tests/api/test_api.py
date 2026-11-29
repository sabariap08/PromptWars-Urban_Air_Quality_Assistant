"""API behavior: auth, validation, error envelope, forecast, plan, rate limits."""

from __future__ import annotations

import asyncio
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.rate_limit import limiter
from app.main import create_app
from tests.conftest import household_body
from tests.settings_factory import make_settings


def create_household(client: TestClient, **overrides: Any) -> dict[str, Any]:
    body = household_body()
    for key, value in overrides.items():
        if key == "routines":
            body["routines"] = value
        else:
            body[key] = value
    response = client.post("/api/v1/households", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def auth(household: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {household['token']}"}


def test_root_redirects_to_api_docs(client: TestClient) -> None:
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/docs"


def test_production_does_not_expose_interactive_docs() -> None:
    config = make_settings(
        app_env="production",
        allowed_origins="https://app.example",
        groq_api_key=secrets.token_urlsafe(24),
        groq_model="llama-3.1-8b-instant",
        mongodb_uri="mongodb://localhost:27017",
        community_hmac_secret=secrets.token_urlsafe(16),
    )
    production = TestClient(create_app(config))
    assert production.get("/", follow_redirects=False).headers["location"] == "/api/v1"
    assert production.get("/docs").status_code == 404
    assert production.get("/redoc").status_code == 404
    assert production.get("/openapi.json").status_code == 404
    assert "docs" not in production.get("/api/v1").json()


def test_favicon_has_no_content(client: TestClient) -> None:
    assert client.get("/favicon.ico").status_code == 204


def test_api_base_returns_links(client: TestClient) -> None:
    response = client.get("/api/v1")
    assert response.status_code == 200
    body = response.json()
    assert body["docs"] == "/docs"
    assert body["health"] == "/api/v1/health"
    assert body["status"] == "/api/v1/status"


def test_community_summary_openapi_contract_is_typed(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    response = schema["paths"]["/api/v1/community/{code}/summary"]["get"]["responses"]["200"]
    assert response["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/CommunitySummary"
    }


def test_docs_csp_allows_swagger_ui_assets(client: TestClient) -> None:
    response = client.get("/docs")
    assert response.status_code == 200
    csp = response.headers["content-security-policy"]
    assert "cdn.jsdelivr.net" in csp
    assert "'unsafe-inline'" in csp


def test_regular_api_csp_stays_strict(client: TestClient) -> None:
    csp = client.get("/api/v1/health").headers["content-security-policy"]
    assert "cdn.jsdelivr.net" not in csp
    assert "script-src 'self'" in csp
    assert "object-src 'none'" in csp
    assert "base-uri 'self'" in csp
    assert "frame-ancestors 'none'" in csp


def test_permissions_policy_disables_unused_browser_features(client: TestClient) -> None:
    policy = client.get("/api/v1/health").headers["permissions-policy"]
    assert "camera=()" in policy
    assert "microphone=()" in policy
    assert "geolocation=()" in policy


def test_health_and_status(client: TestClient) -> None:
    assert client.get("/api/v1/health").json()["status"] == "ok"
    status = client.get("/api/v1/status").json()
    assert status["database"] == "memory"
    assert status["ai"] == "fallback"


def test_location_search_validation_and_success(client: TestClient) -> None:
    assert client.get("/api/v1/locations/search?q=x").status_code == 422
    response = client.get("/api/v1/locations/search?q=Delhi")
    assert response.status_code == 200
    assert response.json()[0]["country"] == "India"


def test_household_requires_and_verifies_token(client: TestClient) -> None:
    household = create_household(client)
    endpoint = f"/api/v1/households/{household['id']}"
    assert client.get(endpoint).status_code == 401
    assert client.get(endpoint, headers={"Authorization": "Bearer wrong"}).status_code == 401
    response = client.get(endpoint, headers=auth(household))
    assert response.status_code == 200
    assert "token_hash" not in response.json()
    assert "token" not in response.json()


async def test_authenticated_access_refreshes_last_seen_once_per_day(
    client: TestClient, services: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = [datetime.now(UTC) + timedelta(days=2)]
    monkeypatch.setattr("app.repositories.in_memory.utc_now", lambda: clock[0])
    household = create_household(client)
    endpoint = f"/api/v1/households/{household['id']}"

    assert client.get(endpoint, headers=auth(household)).status_code == 200
    stored = await services.repositories.households.get(household["id"])
    assert stored is not None
    first_seen = stored["last_seen_at"]
    assert first_seen == clock[0].isoformat()

    clock[0] += timedelta(hours=12)
    assert client.get(endpoint, headers=auth(household)).status_code == 200
    stored = await services.repositories.households.get(household["id"])
    assert stored is not None
    assert stored["last_seen_at"] == first_seen

    clock[0] += timedelta(hours=13)
    assert client.get(endpoint, headers=auth(household)).status_code == 200
    stored = await services.repositories.households.get(household["id"])
    assert stored is not None
    assert stored["last_seen_at"] == clock[0].isoformat()


def test_unknown_fields_and_bad_coordinates_are_rejected(client: TestClient) -> None:
    body = household_body()
    body["surprise"] = "nope"
    response = client.post("/api/v1/households", json=body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    body = household_body()
    body["location"]["lat"] = 120
    assert client.post("/api/v1/households", json=body).status_code == 422


def test_forecast_has_provenance_and_modeled_aqi_label(client: TestClient) -> None:
    response = client.get("/api/v1/air/forecast?lat=28.6&lon=77.2")
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["provenance"] == "modeled"
    assert payload["hours"]
    assert payload["aqi"]["label"] == "CPCB-style AQI, indicative (modeled)"
    assert payload["low_confidence"] is False


def test_plan_and_ask_flow(client: TestClient) -> None:
    household = create_household(client)
    response = client.post(
        f"/api/v1/households/{household['id']}/plan",
        json={"user_note": "Please keep it short"},
        headers=auth(household),
    )
    assert response.status_code == 200, response.text
    plan = response.json()
    assert [item["rank"] for item in plan["recommendations"]] == list(
        range(1, len(plan["recommendations"]) + 1)
    )
    assert plan["narration"]["mode"] == "fallback"
    assert plan["impact"]["limitations"]
    ask = client.post(
        f"/api/v1/households/{household['id']}/ask",
        json={"question": "What should we change first?"},
        headers=auth(household),
    )
    assert ask.status_code == 200
    assert ask.json()["evidence_ids"]
    refusal = client.post(
        f"/api/v1/households/{household['id']}/ask",
        json={"question": "Do I have asthma?"},
        headers=auth(household),
    )
    assert refusal.json()["mode"] == "refusal"


def test_different_households_get_different_plans(client: TestClient) -> None:
    adult_members = household_body()["members"]
    adult_members[1]["age_band"] = "adult"
    adult_members[1]["sensitive"] = False
    first = create_household(client, members=adult_members)
    sensitive_members = household_body()["members"]
    sensitive_members[1]["age_band"] = "adult"
    sensitive_members[1]["sensitive"] = True
    second = create_household(client, members=sensitive_members)
    plans = []
    for household in (first, second):
        response = client.post(
            f"/api/v1/households/{household['id']}/plan", json={}, headers=auth(household)
        )
        assert response.status_code == 200
        plans.append(response.json())
    first_actions = {item["action"] for item in plans[0]["recommendations"]}
    second_actions = {item["action"] for item in plans[1]["recommendations"]}
    assert first_actions != second_actions


def test_indoor_audit_and_community_privacy(client: TestClient) -> None:
    household = create_household(client)
    audit = client.post(
        "/api/v1/indoor/audit",
        json={
            "housing": household["housing"],
            "lat": 28.6,
            "lon": 77.2,
        },
    )
    assert audit.status_code == 200
    assert any(fix["rule_id"] == "IN-HEAT-001" for fix in audit.json()["fixes"])
    summary = client.get("/api/v1/community/Green4U/summary").json()
    assert summary["visible"] is False
    pledge = client.post(
        f"/api/v1/households/{household['id']}/pledges",
        json={"community_code": "Green4U", "action_id": "IN-VENT-001"},
        headers=auth(household),
    )
    assert pledge.status_code == 200
    assert pledge.json()["summary"]["visible"] is False


def test_household_update_failure_uses_conflict_taxonomy(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[str, dict[str, object]]] = []

    async def fail_update(household_id: str, updated: dict[str, object]) -> None:
        calls.append((household_id, updated))

    household = create_household(client)
    monkeypatch.setattr(client.app.state.services.repositories.households, "update", fail_update)
    response = client.put(
        f"/api/v1/households/{household['id']}",
        json=household_body(),
        headers=auth(household),
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "UPDATE_FAILED"
    assert len(calls) == 1
    assert calls[0][0] == household["id"]
    assert calls[0][1]["community_code"] == household_body()["community_code"]


def test_error_envelope_never_leaks_internals(client: TestClient) -> None:
    response = client.get(
        "/api/v1/households/does-not-exist", headers={"Authorization": "Bearer wrong"}
    )
    payload = response.json()
    assert response.status_code == 401
    assert set(payload["error"]) == {"code", "message", "request_id"}
    assert "Traceback" not in response.text
    assert "mongodb://" not in response.text


def test_llm_route_rate_limit(client: TestClient) -> None:
    household = create_household(client)
    endpoint = f"/api/v1/households/{household['id']}/ask"
    headers = auth(household)
    planned = client.post(f"/api/v1/households/{household['id']}/plan", json={}, headers=headers)
    assert planned.status_code == 200
    limiter.reset()
    statuses = [
        client.post(endpoint, json={"question": "What should I do?"}, headers=headers).status_code
        for _ in range(4)
    ]
    assert statuses == [200, 200, 200, 429]
    limited = client.post(endpoint, json={"question": "What next?"}, headers=headers)
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"


def test_llm_inputs_are_length_bounded(client: TestClient) -> None:
    household = create_household(client)
    headers = auth(household)
    too_long = "x" * 301
    plan = client.post(
        f"/api/v1/households/{household['id']}/plan",
        json={"user_note": too_long},
        headers=headers,
    )
    ask = client.post(
        f"/api/v1/households/{household['id']}/ask",
        json={"question": too_long},
        headers=headers,
    )
    assert plan.status_code == 422
    assert ask.status_code == 422


def test_unexpected_error_keeps_cors_and_request_headers(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fail(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("sensitive internal detail")

    monkeypatch.setattr("app.api.deps.create_services", lambda _: client.app.state.services)
    monkeypatch.setattr(client.app.state.services.air, "get_forecast", fail)
    response = client.get(
        "/api/v1/air/forecast?lat=28.6&lon=77.2",
        headers={"Origin": "http://localhost:5173"},
    )
    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert response.headers["x-request-id"] != "none"
    assert response.headers["x-content-type-options"] == "nosniff"
    payload = response.json()
    assert payload["error"]["code"] == "INTERNAL_ERROR"
    assert payload["error"]["request_id"] != "none"
    assert "sensitive internal detail" not in response.text


def test_plan_failure_uses_backend_budget(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def slow_plan(*_args: object, **_kwargs: object) -> dict[str, object]:
        await asyncio.sleep(0.2)
        return {"household_id": "h"}

    client.app.state.config = client.app.state.config.model_copy(
        update={"plan_time_budget_seconds": 0.01}
    )
    monkeypatch.setattr(client.app.state.services.plans, "create_plan", slow_plan)
    household = create_household(client)
    response = client.post(
        f"/api/v1/households/{household['id']}/plan", json={}, headers=auth(household)
    )
    assert response.status_code == 504
    assert response.json()["error"]["code"] == "PLAN_TIME_BUDGET_EXCEEDED"
