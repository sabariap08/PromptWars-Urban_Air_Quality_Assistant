"""Mongo document mapping helpers."""

from __future__ import annotations

from datetime import UTC, datetime

from app.repositories.mongo.documents import _as_datetime_core, _iso, _zoned


def test_as_datetime_core_accepts_datetime_values() -> None:
    moment = datetime(2026, 11, 28, 12, 30, tzinfo=UTC)
    assert _as_datetime_core(moment, _zoned) == moment


def test_as_datetime_core_rejects_invalid_values() -> None:
    assert _as_datetime_core("not-a-date", _zoned) is None
    assert _as_datetime_core(None, _zoned) is None


def test_as_datetime_core_normalizes_iso_text_to_utc() -> None:
    moment = _as_datetime_core("2026-11-28T12:30:00+05:30", _zoned)
    assert moment is not None
    assert moment == datetime(2026, 11, 28, 7, 0, tzinfo=UTC)


def test_iso_passes_through_non_datetime_values() -> None:
    assert _iso("2026-11-28") == "2026-11-28"
