"""Ordered indoor category ranks instead of lexicographic code comparison."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.domain.indoor import window_scheduler
from app.domain.models import HourPoint
from app.services.data_store import breakpoints

BP = breakpoints()
START = datetime(2026, 11, 27, tzinfo=UTC)


def hours_for(pm: float) -> list[HourPoint]:
    return [
        HourPoint(timestamp=START + timedelta(hours=i), values={"pm2_5": pm}) for i in range(28)
    ]


@pytest.mark.parametrize(
    ("pm", "code", "ventilate"),
    [
        (20.0, "good", True),
        (45.0, "satisfactory", True),
        (75.0, "moderate", True),
        (105.0, "poor", False),
    ],
)
def test_window_scheduler_uses_category_order(pm: float, code: str, ventilate: bool) -> None:
    window = window_scheduler(hours_for(pm), BP, now=START, timezone="Asia/Kolkata")
    assert window is not None
    assert window.category_code == code
    assert ("Briefly ventilate" in window.advice) is ventilate


def test_window_scheduler_honors_custom_max_rank() -> None:
    window = window_scheduler(
        hours_for(45.0), BP, max_code="good", now=START, timezone="Asia/Kolkata"
    )
    assert window is not None
    assert "Keep windows closed" in window.advice
