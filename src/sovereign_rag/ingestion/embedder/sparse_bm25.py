"""Sparse BM25 embeddings via fastembed."""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

from qdrant_client.http import models

from sovereign_rag.config import get_settings

if TYPE_CHECKING:
    from fastembed import SparseTextEmbedding


@lru_cache
def _get_model() -> SparseTextEmbedding:
    from fastembed import SparseTextEmbedding

    settings = get_settings()
    return SparseTextEmbedding(model_name=settings.sparse_model)


def embed_sparse_texts(texts: list[str]) -> list[models.SparseVector]:
    """Return Qdrant-compatible sparse vectors."""
    if not texts:
        return []
    model = _get_model()
    result: list[models.SparseVector] = []
    for emb in model.embed(texts):
        result.append(
            models.SparseVector(
                indices=emb.indices.tolist(),
                values=emb.values.tolist(),
            )
        )
    return result
