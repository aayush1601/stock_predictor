"""A tiny in-process token-bucket rate limiter (per client IP).

Adequate for a single-instance dev/demo deployment. For multi-instance production,
back the bucket with Redis (the interface stays the same).
"""
from __future__ import annotations

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, *, per_minute: int = 60, enabled: bool = True) -> None:
        super().__init__(app)
        self._capacity = per_minute
        self._refill_per_sec = per_minute / 60.0
        self._enabled = enabled
        self._buckets: dict[str, tuple[float, float]] = {}  # ip -> (tokens, last_ts)

    def _allow(self, ip: str) -> bool:
        now = time.monotonic()
        tokens, last = self._buckets.get(ip, (float(self._capacity), now))
        tokens = min(self._capacity, tokens + (now - last) * self._refill_per_sec)
        if tokens < 1.0:
            self._buckets[ip] = (tokens, now)
            return False
        self._buckets[ip] = (tokens - 1.0, now)
        return True

    async def dispatch(self, request: Request, call_next) -> Response:
        if not self._enabled or request.url.path in ("/health", "/docs", "/openapi.json"):
            return await call_next(request)
        ip = request.client.host if request.client else "unknown"
        if not self._allow(ip):
            return JSONResponse(
                status_code=429,
                content={"error": {"code": "rate_limited",
                                    "message": "Too many requests. Slow down."}},
            )
        return await call_next(request)
