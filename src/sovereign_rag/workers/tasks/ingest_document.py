"""Document ingestion Celery task."""

from __future__ import annotations

from sovereign_rag.ingestion.runner import run_ingest
from sovereign_rag.logging import configure_logging, get_logger
from sovereign_rag.middleware.http_guard import install_sovereign_http_guard
from sovereign_rag.middleware.sovereign import apply_sovereign_env
from sovereign_rag.workers.celery_app import celery_app
from sovereign_rag.workers.state import set_task_status

logger = get_logger(__name__)


@celery_app.task(
    name="sovereign_rag.workers.tasks.ingest_document.ingest_document",
    bind=True,
    max_retries=2,
)
def ingest_document(
    self,
    task_id: str,
    document_id: str,
    filename: str,
    file_path: str,
) -> dict[str, int | str]:
    """Background PDF ingest: parse → chunk → embed → Qdrant upsert."""
    configure_logging()
    apply_sovereign_env()
    install_sovereign_http_guard()

    def progress(pct: int, stage: str) -> None:
        set_task_status(
            task_id,
            status="running",
            progress_pct=pct,
            stage=stage,
            document_id=document_id,
            filename=filename,
        )

    set_task_status(
        task_id,
        status="pending",
        progress_pct=0,
        stage="queued",
        document_id=document_id,
        filename=filename,
    )

    try:
        result = run_ingest(
            task_id=task_id,
            document_id=document_id,
            filename=filename,
            file_path=file_path,
            on_progress=progress,
        )
        set_task_status(
            task_id,
            status="completed",
            progress_pct=100,
            stage="completed",
            document_id=document_id,
            filename=filename,
            chunks_created=result["chunks_created"],
            error="",
        )
        logger.info("ingest_completed", **result)
        return result
    except Exception as exc:
        set_task_status(
            task_id,
            status="failed",
            progress_pct=0,
            stage="failed",
            document_id=document_id,
            filename=filename,
            error=str(exc),
        )
        logger.exception("ingest_failed", document_id=document_id)
        raise
