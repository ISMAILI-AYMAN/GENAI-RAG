"""Document registry in Redis."""

from __future__ import annotations

from datetime import datetime, timezone

import redis

from sovereign_rag.config import get_settings

DOC_REGISTRY_PREFIX = "doc:"


def _registry_client() -> redis.Redis:
    settings = get_settings()
    url = settings.redis_url.replace("/0", f"/{settings.redis_status_db}")
    return redis.from_url(url, decode_responses=True)


def register_document(document_id: str, filename: str, chunks_created: int) -> None:
    client = _registry_client()
    client.hset(
        f"{DOC_REGISTRY_PREFIX}{document_id}",
        mapping={
            "document_id": document_id,
            "filename": filename,
            "chunks_created": str(chunks_created),
            "ingested_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    client.close()


def list_documents() -> list[dict[str, str]]:
    client = _registry_client()
    docs = [client.hgetall(key) for key in client.scan_iter(f"{DOC_REGISTRY_PREFIX}*")]
    client.close()
    return sorted([d for d in docs if d], key=lambda x: x.get("ingested_at", ""), reverse=True)


def unregister_document(document_id: str) -> None:
    client = _registry_client()
    client.delete(f"{DOC_REGISTRY_PREFIX}{document_id}")
    client.close()
