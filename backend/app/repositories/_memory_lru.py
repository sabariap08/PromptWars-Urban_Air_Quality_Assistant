"""Private bounded LRU mapping shared by in-memory repository stores."""

from __future__ import annotations

from collections import OrderedDict
from typing import Generic, TypeVar

K = TypeVar("K")
V = TypeVar("V")
DEFAULT_MAX_ENTRIES = 1000


class LRUDict(Generic[K, V]):
    """Bounded mapping that evicts least-recently-used entries on insert.

    Args:
        maxsize: Maximum number of retained entries; values below one become one.

    """

    def __init__(self, maxsize: int = DEFAULT_MAX_ENTRIES) -> None:
        """Create an LRU mapping capped at ``maxsize`` entries."""
        self.maxsize = max(1, maxsize)
        self._data: OrderedDict[K, V] = OrderedDict()

    def get(self, key: K) -> V | None:
        """Return a value and mark its key as recently used, or None when absent.

        Args:
            key: Key to look up and promote.

        Returns:
            The stored value, or None when the key is missing.

        """
        if key not in self._data:
            return None
        self._data.move_to_end(key)
        return self._data[key]

    def set(self, key: K, value: V) -> None:
        """Insert a value, refresh its recency, and evict the oldest entry if needed.

        Args:
            key: Key to insert or refresh.
            value: Value associated with ``key``.

        """
        self._data[key] = value
        self._data.move_to_end(key)
        while len(self._data) > self.maxsize:
            self._data.popitem(last=False)

    def pop(self, key: K) -> None:
        """Remove a key if present; no error is raised for a missing key.

        Args:
            key: Key to remove when present.

        """
        self._data.pop(key, None)

    def values(self) -> list[V]:
        """Return values ordered from least to most recently used."""
        return list(self._data.values())

    def __len__(self) -> int:
        return len(self._data)
