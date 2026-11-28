"""Small numeric helpers shared by pure domain modules."""

from __future__ import annotations

import math
from collections.abc import Sequence


def round_significant(value: float, digits: int = 2) -> float:
    """Round to at most `digits` significant figures without trailing false precision."""
    if value == 0 or not math.isfinite(value):
        return 0.0
    magnitude = math.floor(math.log10(abs(value)))
    factor = 10 ** (digits - 1 - magnitude)
    return float(round(value * factor) / factor)


def clamp(value: float, low: float, high: float) -> float:
    """Clamp a value into the inclusive low/high interval."""
    return max(low, min(high, value))


def prefix_sums(values: Sequence[float]) -> list[float]:
    """Return cumulative sums starting with zero for efficient window means."""
    result = [0.0]
    for value in values:
        result.append(result[-1] + value)
    return result


def mean(values: Sequence[float]) -> float:
    """Return the arithmetic mean of values, or zero when the sequence is empty."""
    return sum(values) / len(values) if values else 0.0


def _window_bounds(
    values: Sequence[float | None], start_hour: float, duration_hours: float
) -> tuple[int, int, float]:
    """Return the inclusive first hour, exclusive last hour and clipped end hour."""
    end_hour = min(start_hour + duration_hours, len(values))
    first = max(int(start_hour), 0)
    last = min(math.ceil(end_hour), len(values))
    return first, last, end_hour


def _edge_totals(
    values: Sequence[float | None],
    start_hour: float,
    end_hour: float,
    first: int,
    last: int,
) -> tuple[float, float]:
    """Return weighted value and weight totals for the partial edge hours."""
    total_weight = 0.0
    total_value = 0.0
    for hour in (first, last - 1) if last - first > 1 else (first,):
        if hour >= len(values):
            continue
        overlap = min(end_hour, hour + 1) - max(start_hour, hour)
        value = values[hour]
        if value is not None and overlap > 0:
            total_weight += overlap
            total_value += value * overlap
    return total_value, total_weight


def _interior_totals(cumulative: Sequence[float], first: int, last: int) -> tuple[float, float]:
    """Return weighted value and weight totals for complete interior hours."""
    interior_start, interior_end = first + 1, last - 1
    if interior_end <= interior_start:
        return 0.0, 0.0
    return (
        cumulative[interior_end] - cumulative[interior_start],
        interior_end - interior_start,
    )


def weighted_window_mean(
    values: Sequence[float | None],
    start_hour: float,
    duration_hours: float,
    sums: Sequence[float] | None = None,
) -> float:
    """Fractional-hour mean in O(1) per window when a prefix sum is supplied."""
    first, last, end_hour = _window_bounds(values, start_hour, duration_hours)
    if first >= last:
        return 0.0
    cumulative = sums if sums is not None else prefix_sums([v or 0.0 for v in values])
    edge_value, edge_weight = _edge_totals(values, start_hour, end_hour, first, last)
    interior_value, interior_weight = _interior_totals(cumulative, first, last)
    total_value = edge_value + interior_value
    total_weight = edge_weight + interior_weight
    return total_value / total_weight if total_weight else 0.0
