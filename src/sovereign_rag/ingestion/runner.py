"""End-to-end ingest orchestration for Celery worker."""

from __future__ import annotations

from pathlib import Path

from sovereign_rag.ingestion.chunker import chunk_blocks
from sovereign_rag.ingestion.naive_chunker import naive_chunk_pdf
from sovereign_rag.ingestion.naive_pipeline import upsert_naive_chunks
from sovereign_rag.ingestion.parser.pymupdf_layout import parse_pdf
from sovereign_rag.ingestion.pipeline import upsert_chunks
from sovereign_rag.ingestion.embedder import bge_embedder
from sovereign_rag.logging import get_logger

logger = get_logger(__name__)


def run_ingest(
    task_id: str,
    document_id: str,
    filename: str,
    file_path: str,
    on_progress: callable,
) -> dict[str, int | str]:
    """Parse, chunk, embed, and upsert a PDF."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Upload not found: {file_path}")

    on_progress(10, "parsing")
    blocks = parse_pdf(str(path))
    logger.info(
        "parsed_blocks",
        count=len(blocks),
        document_id=document_id,
        task_id=task_id,
        request_id=task_id,
    )

    on_progress(30, "chunking")
    chunks = chunk_blocks(blocks)
    if not chunks:
        raise ValueError("No chunks extracted from document")

    naive_chunks = naive_chunk_pdf(str(path))
    if not naive_chunks:
        raise ValueError("No naive chunks extracted from document")

    on_progress(60, "embedding")
    try:
        sovereign_count = upsert_chunks(
            document_id=document_id,
            filename=filename,
            task_id=task_id,
            chunks=chunks,
            on_progress=lambda pct: on_progress(pct, "upserting_sovereign"),
        )
        naive_count = upsert_naive_chunks(
            document_id=document_id,
            filename=filename,
            task_id=task_id,
            chunks=naive_chunks,
            on_progress=lambda pct: on_progress(pct, "upserting_naive"),
        )
    finally:
        bge_embedder.unload_model()

    on_progress(100, "completed")
    logger.info(
        "ingest_complete",
        document_id=document_id,
        task_id=task_id,
        request_id=task_id,
        chunks_sovereign=sovereign_count,
        chunks_naive=naive_count,
    )
    return {
        "document_id": document_id,
        "chunks_created": sovereign_count,
        "chunks_naive": naive_count,
        "status": "completed",
    }
