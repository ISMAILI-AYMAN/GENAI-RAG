"""Shared FastAPI dependencies."""

from __future__ import annotations

import redis.asyncio as aioredis

from sovereign_rag.config import get_settings


async def get_redis() -> aioredis.Redis:
    """Return async Redis client for status DB."""
    settings = get_settings()
    return aioredis.from_url(
        settings.redis_url.replace("/0", f"/{settings.redis_status_db}"),
        decode_responses=True,
    )
