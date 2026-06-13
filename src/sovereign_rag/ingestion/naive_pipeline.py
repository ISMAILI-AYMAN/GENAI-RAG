"""Dense-only upsert for documents_naive baseline collection."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import datetime, timezone

from qdrant_client.http import models

from sovereign_rag.config import get_settings
from sovereign_rag.ingestion.chunker import ChunkRecord
from sovereign_rag.ingestion.embedder.bge_embedder import embed_texts
from sovereign_rag.storage.document_ops import delete_document_points
from sovereign_rag.storage.qdrant_client import get_qdrant_client
from sovereign_rag.storage.schemas import ChunkPayload

BATCH_SIZE = 100


def upsert_naive_chunks(
    document_id: str,
    filename: str,
    task_id: str,
    chunks: list[ChunkRecord],
    on_progress: Callable[[int], None] | None = None,
) -> int:
    """Embed (dense only) and upsert into documents_naive."""
    settings = get_settings()
    client = get_qdrant_client()
    collection = settings.collection_naive

    delete_document_points(document_id, collection)

    total = len(chunks)
    upserted = 0

    for batch_start in range(0, total, BATCH_SIZE):
        batch = chunks[batch_start : batch_start + BATCH_SIZE]
        texts = [c.content for c in batch]
        dense = embed_texts(texts)
        points: list[models.PointStruct] = []

        for chunk, dense_vec in zip(batch, dense, strict=True):
            chunk_id = f"{document_id}:naive:{chunk.chunk_index}"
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
                    vector={"dense": dense_vec},
                    payload=payload.model_dump(mode="json"),
                )
            )

        client.upsert(collection_name=collection, points=points)
        upserted += len(points)
        if on_progress and total:
            pct = 60 + int(30 * upserted / total)
            on_progress(pct)

    return upserted
