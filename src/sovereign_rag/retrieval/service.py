"""Retrieval orchestration with latency tracking."""

from __future__ import annotations

import time
from dataclasses import dataclass

from fastapi.concurrency import run_in_threadpool

from sovereign_rag.config import get_settings
from sovereign_rag.retrieval.hybrid_search import SearchHit, hybrid_search
from sovereign_rag.retrieval.reranker import rerank_hits


@dataclass
class RetrievalResult:
    chunks: list[SearchHit]
    latency_ms: dict[str, int]


async def retrieve(query: str, collection: str | None = None) -> RetrievalResult:
    """Path A: hybrid search + cross-encoder rerank (150ms KPI scope)."""
    settings = get_settings()
    coll = collection or settings.collection_sovereign
    t0 = time.perf_counter()

    search_result = await run_in_threadpool(hybrid_search, query, None, coll)

    t_rerank = time.perf_counter()
    ranked = await run_in_threadpool(rerank_hits, query, search_result.hits)
    rerank_ms = int((time.perf_counter() - t_rerank) * 1000)

    total_ms = int((time.perf_counter() - t0) * 1000)

    return RetrievalResult(
        chunks=ranked,
        latency_ms={
            "embed": search_result.embed_ms,
            "qdrant": search_result.qdrant_ms,
            "rerank": rerank_ms,
            "total": total_ms,
        },
    )
