"""k-anonymity rule for community aggregates. Pure decision logic."""

from __future__ import annotations

from app.domain.models import CommunitySummary


def visible_counts(counts: dict[str, int], threshold: int) -> CommunitySummary:
    """Expose action counts only when enough distinct contributors exist."""
    visible = sum(counts.values()) >= threshold
    return CommunitySummary(
        visible=visible,
        action_counts=dict(sorted(counts.items())) if visible else {},
        threshold=threshold,
        message="Not enough participants yet. Counts appear only for privacy."
        if not visible
        else "",
    )
