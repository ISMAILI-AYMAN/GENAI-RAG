"""Multi-variant query expansion merge — used by Phase 3 full query."""

from __future__ import annotations

from sovereign_rag.config import get_settings
from sovereign_rag.retrieval.hybrid_search import SearchHit, hybrid_search_hits
from sovereign_rag.retrieval.rrf import reciprocal_rank_fusion


def search_variants(variants: list[str], collection: str | None = None) -> list[SearchHit]:
    """Run hybrid search per variant and merge via client-side RRF."""
    settings = get_settings()
    if not variants:
        return []

    per_variant: list[list[SearchHit]] = [
        hybrid_search_hits(v, collection=collection) for v in variants
    ]
    id_to_hit: dict[str, SearchHit] = {}
    ranked_ids: list[list[str]] = []

    for hits in per_variant:
        ids: list[str] = []
        for hit in hits:
            if hit.chunk_id:
                id_to_hit[hit.chunk_id] = hit
                ids.append(hit.chunk_id)
        ranked_ids.append(ids)

    fused = reciprocal_rank_fusion(ranked_ids, k=settings.rrf_k)
    merged: list[SearchHit] = []
    for chunk_id, score in fused:
        hit = id_to_hit.get(chunk_id)
        if hit:
            merged.append(
                SearchHit(
                    chunk_id=hit.chunk_id,
                    content=hit.content,
                    filename=hit.filename,
                    page=hit.page,
                    score=score,
                    document_id=hit.document_id,
                )
            )
    return merged
