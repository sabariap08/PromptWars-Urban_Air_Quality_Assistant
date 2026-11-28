"""TTL caches with single-flight coalescing for identical async work."""

from __future__ import annotations

import asyncio
import hashlib
import json
from collections.abc import Awaitable, Callable, Hashable
from typing import TypeVar

from cachetools import TTLCache

T = TypeVar("T")


class AsyncTTLCache:
    """In-memory TTL cache; concurrent misses for a key share one factory call."""

    def __init__(self, maxsize: int = 256, ttl_seconds: int = 7200) -> None:
        """Create a bounded TTL cache with per-key single-flight locks."""
        self._store: TTLCache[Hashable, object] = TTLCache(maxsize=maxsize, ttl=ttl_seconds)
        self._locks: dict[Hashable, asyncio.Lock] = {}
        self._guard = asyncio.Lock()

    async def get_or_create(self, key: Hashable, factory: Callable[[], Awaitable[T]]) -> T:
        """Return cached ``key`` value or run ``factory`` once for concurrent misses.

        Args:
            key: Hashable cache key.
            factory: Async callable that produces the value on a cache miss.

        Returns:
            The cached or freshly produced value.

        Raises:
            Exception: Any error raised by the factory is propagated and not cached.

        """
        cached = self._store.get(key)
        if cached is not None:
            return cached  # type: ignore[return-value]
        async with self._guard:
            lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            cached = self._store.get(key)
            if cached is None:
                cached = await factory()
                self._store[key] = cached
            return cached  # type: ignore[return-value]

    def clear(self) -> None:
        """Discard cached values and pending key locks."""
        self._store.clear()
        self._locks.clear()


def stable_hash(payload: object) -> str:
    """Return a stable SHA-256 hash of a deterministically serialized payload."""
    serialized = json.dumps(payload, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
