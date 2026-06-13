"""Document management routes."""

from __future__ import annotations

from fastapi import APIRouter, Response

from sovereign_rag.api.schemas import DocumentListResponse, DocumentSummary
from sovereign_rag.ingestion.document_store import delete_document_file
from sovereign_rag.ingestion.registry import list_documents, unregister_document
from sovereign_rag.config import get_settings
from sovereign_rag.storage.document_ops import delete_document_points

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=DocumentListResponse)
async def list_ingested_documents() -> DocumentListResponse:
    docs = [DocumentSummary(**d) for d in list_documents()]
    return DocumentListResponse(documents=docs)


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: str, response: Response) -> None:
    settings = get_settings()
    delete_document_points(document_id, settings.collection_sovereign)
    delete_document_points(document_id, settings.collection_naive)
    delete_document_file(document_id)
    unregister_document(document_id)
    response.status_code = 204
