"""API request/response schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class IngestResponse(BaseModel):
    task_id: str
    document_id: str


class TaskStatusResponse(BaseModel):
    status: str
    progress_pct: int = 0
    document_id: str = ""
    filename: str = ""
    stage: str = ""
    error: str | None = None
    chunks_created: int = 0


class DocumentSummary(BaseModel):
    document_id: str
    filename: str
    chunks_created: str = "0"
    ingested_at: str = ""


class DocumentListResponse(BaseModel):
    documents: list[DocumentSummary]


class RetrieveRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4096)
    collection: str | None = None


class RetrievedChunk(BaseModel):
    chunk_id: str
    content: str
    filename: str
    page: int
    score: float
    document_id: str = ""


class RetrieveResponse(BaseModel):
    chunks: list[RetrievedChunk]
    latency_ms: dict[str, int]


class QueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4096)
    collection: str | None = None


class Citation(BaseModel):
    filename: str
    page: int
    chunk_id: str = ""


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    retrieval_loops: int
    request_id: str


class EvalRunResponse(BaseModel):
    task_id: str
    run_name: str
