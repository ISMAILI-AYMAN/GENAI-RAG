"""Qdrant native hybrid search with prefetch + RRF."""

from __future__ import annotations

import time
from dataclasses import dataclass

from qdrant_client.http import models

from sovereign_rag.config import get_settings
from sovereign_rag.ingestion.embedder.bge_embedder import embed_texts
from sovereign_rag.ingestion.embedder.sparse_bm25 import embed_sparse_texts
from sovereign_rag.storage.qdrant_client import get_qdrant_client


@dataclass
class SearchHit:
    chunk_id: str
    content: str
    filename: str
    page: int
    score: float
    document_id: str = ""


@dataclass
class HybridSearchResult:
    hits: list[SearchHit]
    embed_ms: int
    qdrant_ms: int


def _points_to_hits(points: list) -> list[SearchHit]:
    hits: list[SearchHit] = []
    for point in points:
        payload = point.payload or {}
        hits.append(
            SearchHit(
                chunk_id=str(payload.get("chunk_id", "")),
                content=str(payload.get("content", "")),
                filename=str(payload.get("filename", "")),
                page=int(payload.get("page", 0)),
                score=float(point.score or 0.0),
                document_id=str(payload.get("document_id", "")),
            )
        )
    return hits


def hybrid_search(
    query: str,
    limit: int | None = None,
    collection: str | None = None,
) -> HybridSearchResult:
    """Run dense+sparse embed then Qdrant prefetch with native RRF."""
    settings = get_settings()
    client = get_qdrant_client()
    coll = collection or settings.collection_sovereign
    prefetch_limit = limit or settings.hybrid_prefetch_limit

    t_embed = time.perf_counter()
    dense_vec = embed_texts([query])[0]
    sparse_vec = embed_sparse_texts([query])[0]
    embed_ms = int((time.perf_counter() - t_embed) * 1000)

    t_qdrant = time.perf_counter()
    response = client.query_points(
        collection_name=coll,
        prefetch=[
            models.Prefetch(query=dense_vec, using="dense", limit=prefetch_limit),
            models.Prefetch(query=sparse_vec, using="sparse", limit=prefetch_limit),
        ],
        query=models.FusionQuery(fusion=models.Fusion.RRF),
        limit=prefetch_limit,
        with_payload=True,
    )
    qdrant_ms = int((time.perf_counter() - t_qdrant) * 1000)

    return HybridSearchResult(
        hits=_points_to_hits(response.points),
        embed_ms=embed_ms,
        qdrant_ms=qdrant_ms,
    )


def hybrid_search_hits(
    query: str,
    limit: int | None = None,
    collection: str | None = None,
) -> list[SearchHit]:
    """Convenience wrapper returning hits only."""
    return hybrid_search(query, limit=limit, collection=collection).hits


def dense_only_search(
    query: str,
    limit: int = 5,
    collection: str | None = None,
) -> list[SearchHit]:
    """Dense-only search for baseline comparisons."""
    settings = get_settings()
    client = get_qdrant_client()
    coll = collection or settings.collection_sovereign
    dense_vec = embed_texts([query])[0]

    response = client.query_points(
        collection_name=coll,
        query=dense_vec,
        using="dense",
        limit=limit,
        with_payload=True,
    )

    return [
        SearchHit(
            chunk_id=str((p.payload or {}).get("chunk_id", "")),
            content=str((p.payload or {}).get("content", "")),
            filename=str((p.payload or {}).get("filename", "")),
            page=int((p.payload or {}).get("page", 0)),
            score=float(p.score or 0.0),
            document_id=str((p.payload or {}).get("document_id", "")),
        )
        for p in response.points
    ]
