"""Dense embedding via sentence-transformers BGE."""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

import numpy as np

from sovereign_rag.config import get_settings

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer


@lru_cache
def _get_model() -> SentenceTransformer:
    from sentence_transformers import SentenceTransformer

    settings = get_settings()
    return SentenceTransformer(settings.dense_model, device=settings.embedding_device)


def embed_texts(texts: list[str], batch_size: int = 8) -> list[list[float]]:
    """Return L2-normalized dense vectors."""
    if not texts:
        return []
    model = _get_model()
    vectors = model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return np.asarray(vectors, dtype=np.float32).tolist()


def unload_model() -> None:
    """Release GPU memory after ingest batch."""
    _get_model.cache_clear()
