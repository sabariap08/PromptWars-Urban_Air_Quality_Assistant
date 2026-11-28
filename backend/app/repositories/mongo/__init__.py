"""MongoDB Atlas repositories with idempotent indexes and TTL expiry."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from .client import MongoRepositories
from .documents import Document, _as_datetime_core
from .documents import _iso as _iso
from .documents import _zoned as _zoned
from .households import MongoHouseholds
from .narrations import MongoNarrations
from .plans import MongoPlans
from .pledges import MongoPledges
from .snapshots import MongoSnapshots

SNAPSHOT_TTL_SECONDS = 7200
PLAN_TTL_SECONDS = 7200
PLEDGE_TTL_SECONDS = 30 * 86400
DAY_SECONDS = 86400


def utc_now() -> datetime:
    """Return the current UTC instant for Mongo document expiries."""
    return datetime.now(UTC)


def _as_datetime(value: object) -> datetime | None:
    return _as_datetime_core(value, _zoned)


def _expiry(ttl_seconds: int) -> datetime:
    return utc_now() + timedelta(seconds=ttl_seconds)


for _repository_class in (
    MongoHouseholds,
    MongoNarrations,
    MongoPlans,
    MongoPledges,
    MongoRepositories,
    MongoSnapshots,
):
    _repository_class.__module__ = __name__


__all__ = [
    "DAY_SECONDS",
    "PLAN_TTL_SECONDS",
    "PLEDGE_TTL_SECONDS",
    "SNAPSHOT_TTL_SECONDS",
    "Document",
    "MongoHouseholds",
    "MongoNarrations",
    "MongoPlans",
    "MongoPledges",
    "MongoRepositories",
    "MongoSnapshots",
    "utc_now",
]
