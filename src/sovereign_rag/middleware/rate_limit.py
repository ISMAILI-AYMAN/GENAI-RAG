"""Simple in-memory rate limiting per client IP."""

from __future__ import annotations

import time
from collections import defaultdict
from typing import Final

from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from sovereign_rag.config import get_settings

RATE_LIMITED_PREFIXES: Final[tuple[str, ...]] = ("/query", "/ingest", "/eval")


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Token-bucket rate limiter for write-heavy API routes."""

    def __init__(self, app, requests_per_minute: int = 60) -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self._limit = requests_per_minute
        self._hits: dict[str, list[float]] = defaultdict(list)

    def _client_key(self, request: Request) -> str:
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        if request.client:
            return request.client.host
        return "unknown"

    def _allow(self, key: str) -> bool:
        now = time.monotonic()
        window_start = now - 60.0
        recent = [t for t in self._hits[key] if t >= window_start]
        if len(recent) >= self._limit:
            self._hits[key] = recent
            return False
        recent.append(now)
        self._hits[key] = recent
        return True

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if not any(request.url.path.startswith(p) for p in RATE_LIMITED_PREFIXES):
            return await call_next(request)

        key = self._client_key(request)
        if not self._allow(key):
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded — retry after 60 seconds",
            )
        return await call_next(request)


def add_rate_limit_middleware(app) -> None:  # type: ignore[no-untyped-def]
    settings = get_settings()
    if settings.rate_limit_per_minute > 0:
        app.add_middleware(RateLimitMiddleware, requests_per_minute=settings.rate_limit_per_minute)
