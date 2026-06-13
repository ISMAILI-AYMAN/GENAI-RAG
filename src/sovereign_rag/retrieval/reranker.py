"""CPU cross-encoder reranker."""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

from sovereign_rag.config import get_settings
from sovereign_rag.retrieval.hybrid_search import SearchHit

if TYPE_CHECKING:
    from sentence_transformers import CrossEncoder


@lru_cache
def _get_reranker() -> CrossEncoder:
    from sentence_transformers import CrossEncoder

    settings = get_settings()
    return CrossEncoder(settings.rerank_model, device="cpu")


def rerank_hits(
    query: str,
    hits: list[SearchHit],
    top_n: int | None = None,
    return_k: int | None = None,
) -> list[SearchHit]:
    """Rerank top_n hits and return top return_k results."""
    settings = get_settings()
    n = top_n or settings.rerank_top_n
    k = return_k or settings.rerank_return_k

    if not hits:
        return []

    candidates = hits[:n]
    if len(candidates) == 1:
        return candidates

    model = _get_reranker()
    pairs = [(query, hit.content) for hit in candidates]
    scores = model.predict(pairs)

    scored = sorted(
        zip(candidates, scores, strict=True),
        key=lambda item: float(item[1]),
        reverse=True,
    )
    result: list[SearchHit] = []
    for hit, score in scored[:k]:
        result.append(
            SearchHit(
                chunk_id=hit.chunk_id,
                content=hit.content,
                filename=hit.filename,
                page=hit.page,
                score=float(score),
                document_id=hit.document_id,
            )
        )
    return result
