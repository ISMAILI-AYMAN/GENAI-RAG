"""Ingest API routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, File, UploadFile

from sovereign_rag.api.schemas import IngestResponse, TaskStatusResponse
from sovereign_rag.ingestion.document_store import save_upload_atomic
from sovereign_rag.logging import get_logger
from sovereign_rag.workers.celery_app import celery_app
from sovereign_rag.workers.state import get_task_status, set_task_status

logger = get_logger(__name__)
router = APIRouter(prefix="/ingest", tags=["ingest"])

INGEST_TASK = "sovereign_rag.workers.tasks.ingest_document.ingest_document"


@router.post("", status_code=202, response_model=IngestResponse)
async def ingest_document_route(file: UploadFile = File(...)) -> IngestResponse:
    """Upload PDF and enqueue async ingestion."""
    document_id, filename, path = await save_upload_atomic(file)
    task_id = str(uuid.uuid4())

    set_task_status(
        task_id,
        status="pending",
        progress_pct=0,
        stage="accepted",
        document_id=document_id,
        filename=filename,
    )

    celery_app.send_task(
        INGEST_TASK,
        kwargs={
            "task_id": task_id,
            "document_id": document_id,
            "filename": filename,
            "file_path": str(path),
        },
        queue="ingest",
        task_id=task_id,
    )

    logger.info(
        "ingest_enqueued",
        task_id=task_id,
        request_id=task_id,
        document_id=document_id,
        filename=filename,
    )
    return IngestResponse(task_id=task_id, document_id=document_id)


@router.get("/{task_id}", response_model=TaskStatusResponse)
async def get_ingest_status(task_id: str) -> TaskStatusResponse:
    """Poll ingestion task status."""
    data = get_task_status(task_id)
    if not data:
        return TaskStatusResponse(status="unknown", progress_pct=0)

    return TaskStatusResponse(
        status=data.get("status", "unknown"),
        progress_pct=int(data.get("progress_pct", 0)),
        document_id=data.get("document_id", ""),
        filename=data.get("filename", ""),
        stage=data.get("stage", ""),
        error=data.get("error") or None,
        chunks_created=int(data.get("chunks_created", 0) or 0),
    )
