"""Pure document mapping helpers shared by the Mongo repositories."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

Document = dict[str, Any]
Zoned = Callable[[datetime], datetime]


def _zoned(moment: datetime) -> datetime:
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)


def _as_datetime_core(value: Any, zoned: Zoned) -> datetime | None:
    if isinstance(value, datetime):
        return zoned(value)
    try:
        return zoned(datetime.fromisoformat(str(value)))
    except (TypeError, ValueError):
        return None


def _iso(value: Any) -> Any:
    return value.isoformat() if isinstance(value, datetime) else value
