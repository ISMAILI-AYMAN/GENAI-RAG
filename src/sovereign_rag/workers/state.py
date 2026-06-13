"""Redis-backed task status helpers."""

from __future__ import annotations

from typing import Any

import redis

from sovereign_rag.config import get_settings

TASK_TTL_SECONDS = 7 * 24 * 3600


def _status_client() -> redis.Redis:
    settings = get_settings()
    url = settings.redis_url.replace("/0", f"/{settings.redis_status_db}")
    return redis.from_url(url, decode_responses=True)


def set_task_status(task_id: str, **fields: Any) -> None:
    """Update task status hash in Redis DB2."""
    client = _status_client()
    key = f"task:{task_id}"
    client.hset(key, mapping={k: str(v) for k, v in fields.items()})
    client.expire(key, TASK_TTL_SECONDS)
    client.close()


def get_task_status(task_id: str) -> dict[str, str]:
    """Read task status hash."""
    client = _status_client()
    data = client.hgetall(f"task:{task_id}")
    client.close()
    return data
