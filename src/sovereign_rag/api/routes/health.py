"""Health and readiness probes."""

from __future__ import annotations

import httpx
import redis
from celery import Celery
from fastapi import APIRouter, Response

from sovereign_rag.config import get_settings
from sovereign_rag.storage.qdrant_client import get_qdrant_client

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    """Liveness probe — process alive."""
    return {"status": "ok"}


@router.get("/ready")
async def ready(response: Response) -> dict[str, object]:
    """Readiness probe — all dependencies reachable."""
    settings = get_settings()
    checks: dict[str, bool] = {
        "redis": False,
        "qdrant": False,
        "ollama": False,
        "celery_ingest": False,
        "celery_eval": False,
    }

    try:
        r = redis.from_url(settings.redis_url)
        checks["redis"] = bool(r.ping())
        r.close()
    except redis.RedisError:
        pass

    try:
        client = get_qdrant_client()
        checks["qdrant"] = client.collection_exists(settings.collection_sovereign)
    except Exception:
        pass

    try:
        async with httpx.AsyncClient(timeout=5.0) as http:
            resp = await http.get(f"{settings.ollama_host}/api/tags")
            checks["ollama"] = resp.status_code == 200
    except httpx.HTTPError:
        pass

    celery_app = Celery(broker=settings.redis_url, backend=settings.celery_result_backend)
    try:
        ping = celery_app.control.inspect(timeout=3.0).ping() or {}
        for worker_name in ping:
            if "ingest" in worker_name:
                checks["celery_ingest"] = True
            if "eval" in worker_name:
                checks["celery_eval"] = True
    except Exception:
        pass

    all_ok = all(checks.values())
    response.status_code = 200 if all_ok else 503
    return {"ready": all_ok, "checks": checks}
