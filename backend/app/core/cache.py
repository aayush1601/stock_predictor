"""Pluggable async cache: in-memory (default) or Redis.

Used to memoize expensive agent runs and data fetches. The Redis backend is
imported lazily so the offline core never needs the ``redis`` package.
"""
from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Protocol


class Cache(Protocol):
    """Minimal async cache interface."""

    async def get(self, key: str) -> Any | None: ...
    async def set(self, key: str, value: Any, ttl: int | None = None) -> None: ...


class InMemoryCache:
    """Thread/async-safe TTL cache backed by a dict. Fine for single-process dev."""

    def __init__(self, default_ttl: int = 900) -> None:
        self._default_ttl = default_ttl
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Any | None:
        async with self._lock:
            item = self._store.get(key)
            if item is None:
                return None
            expires_at, value = item
            if expires_at < time.time():
                self._store.pop(key, None)
                return None
            return value

    async def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        async with self._lock:
            expires_at = time.time() + (ttl or self._default_ttl)
            self._store[key] = (expires_at, value)


class RedisCache:
    """Redis-backed cache. JSON-serializes values."""

    def __init__(self, url: str, default_ttl: int = 900) -> None:
        import redis.asyncio as redis  # lazy import

        self._client = redis.from_url(url, decode_responses=True)
        self._default_ttl = default_ttl

    async def get(self, key: str) -> Any | None:
        raw = await self._client.get(key)
        return json.loads(raw) if raw is not None else None

    async def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        await self._client.set(key, json.dumps(value, default=str), ex=ttl or self._default_ttl)


def build_cache(backend: str, redis_url: str, ttl: int) -> Cache:
    """Factory selecting a cache implementation from config."""
    if backend == "redis":
        return RedisCache(redis_url, ttl)
    return InMemoryCache(ttl)
