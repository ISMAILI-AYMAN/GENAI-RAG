"""Qdrant collection bootstrap — dense HNSW + sparse BM25."""

from __future__ import annotations

from qdrant_client import QdrantClient
from qdrant_client.http import models

from sovereign_rag.config import DENSE_VECTOR_SIZE, get_settings
from sovereign_rag.logging import get_logger

logger = get_logger(__name__)

PAYLOAD_INDEXES: list[tuple[str, models.PayloadSchemaType]] = [
    ("document_id", models.PayloadSchemaType.KEYWORD),
    ("filename", models.PayloadSchemaType.KEYWORD),
    ("page", models.PayloadSchemaType.INTEGER),
    ("chunk_id", models.PayloadSchemaType.KEYWORD),
]


def _collection_vectors() -> tuple[dict[str, models.VectorParams], dict[str, models.SparseVectorParams]]:
    dense = models.VectorParams(
        size=DENSE_VECTOR_SIZE,
        distance=models.Distance.COSINE,
        hnsw_config=models.HnswConfigDiff(m=16, ef_construct=100),
    )
    sparse = models.SparseVectorParams(modifier=models.Modifier.IDF)
    return {"dense": dense}, {"sparse": sparse}


def ensure_collection(client: QdrantClient, name: str) -> None:
    """Create collection and payload indexes if missing."""
    vectors, sparse_vectors = _collection_vectors()
    exists = client.collection_exists(name)
    if not exists:
        client.create_collection(
            collection_name=name,
            vectors_config=vectors,
            sparse_vectors_config=sparse_vectors,
        )
        logger.info("collection_created", collection=name)
    for field_name, schema_type in PAYLOAD_INDEXES:
        client.create_payload_index(
            collection_name=name,
            field_name=field_name,
            field_schema=schema_type,
        )
    logger.info("collection_ready", collection=name, existed=exists)


def init_all_collections(client: QdrantClient | None = None) -> None:
    """Bootstrap sovereign and naive collections."""
    settings = get_settings()
    qdrant = client or QdrantClient(url=settings.qdrant_url)
    ensure_collection(qdrant, settings.collection_sovereign)
    ensure_collection(qdrant, settings.collection_naive)
