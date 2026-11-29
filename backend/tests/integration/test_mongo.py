"""MongoDB smoke test; opt in with RUN_MONGO_INTEGRATION=1."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.repositories.mongo import MongoRepositories

RUN_MONGO_INTEGRATION = os.getenv("RUN_MONGO_INTEGRATION") == "1"
URI = os.getenv("MONGODB_URI") if RUN_MONGO_INTEGRATION else None
pytestmark = pytest.mark.skipif(
    not URI,
    reason="set RUN_MONGO_INTEGRATION=1 and MONGODB_URI to run this smoke test",
)


@pytest.mark.asyncio
async def test_mongo_repositories_smoke() -> None:
    assert URI is not None
    db_name = f"ua_smoke_{uuid.uuid4().hex[:8]}"
    repositories = MongoRepositories(URI, db_name)
    try:
        await repositories.create_indexes()
        moment = datetime.now(UTC)
        household: dict[str, Any] = {
            "id": "smoke-household",
            "token_hash": "smoke-hash",
            "last_seen_at": (moment - timedelta(days=2)).isoformat(),
        }
        await repositories.households.create(household)
        assert await repositories.households.get(household["id"]) is not None
        assert await repositories.households.touch_last_seen(household["id"]) is True

        await repositories.snapshots.put(
            {"key": "smoke", "expires_at": (moment + timedelta(hours=2)).isoformat()}
        )
        await repositories.plans.put(
            {
                "id": "smoke-plan",
                "household_id": household["id"],
                "generated_at": moment.isoformat(),
            }
        )
        await repositories.pledges.add(
            {
                "pledge_id": "smoke-pledge",
                "community_code": "Green4U",
                "action_id": "IN-VENT-001",
                "iso_week": moment.strftime("%G-W%V"),
                "household_ref": "smoke-ref",
            }
        )
        await repositories.narrations.put("smoke-narration", {"output": {"summary": "smoke"}}, 60)

        assert await repositories.snapshots.get("smoke") is not None
        assert await repositories.narrations.get("smoke-narration") is not None
    finally:
        await repositories.client.drop_database(db_name)
        await repositories.close()
