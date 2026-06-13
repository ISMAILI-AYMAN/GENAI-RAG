"""Embed and upsert chunks — worker-only (ML dependencies)."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import datetime, timezone

from qdrant_client.http import models

from sovereign_rag.config import get_settings
from sovereign_rag.ingestion.chunker import ChunkRecord
from sovereign_rag.ingestion.embedder.bge_embedder import embed_texts
from sovereign_rag.ingestion.embedder.sparse_bm25 import embed_sparse_texts
from sovereign_rag.ingestion.registry import register_document
from sovereign_rag.storage.document_ops import delete_document_points
from sovereign_rag.storage.qdrant_client import get_qdrant_client
from sovereign_rag.storage.schemas import ChunkPayload

BATCH_SIZE = 100


def upsert_chunks(
    document_id: str,
    filename: str,
    task_id: str,
    chunks: list[ChunkRecord],
    on_progress: Callable[[int], None] | None = None,
) -> int:
    """Embed and upsert chunks into documents_sovereign."""
    settings = get_settings()
    client = get_qdrant_client()
    collection = settings.collection_sovereign

    delete_document_points(document_id, collection)

    total = len(chunks)
    upserted = 0

    for batch_start in range(0, total, BATCH_SIZE):
        batch = chunks[batch_start : batch_start + BATCH_SIZE]
        texts = [c.content for c in batch]
        dense = embed_texts(texts)
        sparse = embed_sparse_texts(texts)
        points: list[models.PointStruct] = []

        for chunk, dense_vec, sparse_vec in zip(batch, dense, sparse, strict=True):
            chunk_id = f"{document_id}:{chunk.chunk_index}"
            point_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, chunk_id))
            payload = ChunkPayload(
                chunk_id=chunk_id,
                content=chunk.content,
                document_id=document_id,
                filename=filename,
                page=chunk.page,
                parent_header_id=chunk.parent_header_id,
                header_chain=chunk.header_chain,
                chunk_index=chunk.chunk_index,
                block_type=chunk.block_type,  # type: ignore[arg-type]
                ingest_task_id=task_id,
                ingested_at=datetime.now(timezone.utc),
            )
            points.append(
                models.PointStruct(
                    id=point_id,
                    vector={"dense": dense_vec, "sparse": sparse_vec},
                    payload=payload.model_dump(mode="json"),
                )
            )

        client.upsert(collection_name=collection, points=points)
        upserted += len(points)
        if on_progress:
            pct = 60 + int(30 * upserted / max(total, 1))
            on_progress(pct)

    register_document(document_id, filename, upserted)
    return upserted
