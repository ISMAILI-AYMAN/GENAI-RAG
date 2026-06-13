"""Widened hybrid search fallback on original prompt."""

from __future__ import annotations

from sovereign_rag.config import get_settings
from sovereign_rag.retrieval.hybrid_search import SearchHit, hybrid_search_hits


def fallback_search(query: str, collection: str | None = None) -> list[SearchHit]:
    """Single widened hybrid search — no transform."""
    settings = get_settings()
    return hybrid_search_hits(
        query,
        limit=settings.fallback_prefetch_limit,
        collection=collection,
    )
