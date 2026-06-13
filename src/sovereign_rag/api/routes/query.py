"""Query API routes — retrieve, full query, SSE stream."""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from sovereign_rag.agents.generator import extract_citations
from sovereign_rag.agents.orchestrator import InsufficientContextError, run_query, run_query_stream
from sovereign_rag.api.schemas import (
    Citation,
    QueryRequest,
    QueryResponse,
    RetrieveRequest,
    RetrieveResponse,
    RetrievedChunk,
)
from sovereign_rag.retrieval.service import retrieve

router = APIRouter(prefix="/query", tags=["query"])


@router.post("/retrieve", response_model=RetrieveResponse)
async def retrieve_chunks(body: RetrieveRequest) -> RetrieveResponse:
    try:
        result = await retrieve(body.query, collection=body.collection)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Retrieval failed: {exc}") from exc

    if not result.chunks:
        raise HTTPException(status_code=404, detail="No matching chunks in corpus")

    return RetrieveResponse(
        chunks=[
            RetrievedChunk(
                chunk_id=c.chunk_id,
                content=c.content,
                filename=c.filename,
                page=c.page,
                score=c.score,
                document_id=c.document_id,
            )
            for c in result.chunks
        ],
        latency_ms=result.latency_ms,
    )


@router.post("", response_model=QueryResponse)
async def query_full(body: QueryRequest) -> QueryResponse:
    try:
        result = await run_query(body.query, collection=body.collection)
    except InsufficientContextError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INSUFFICIENT_CONTEXT",
                "message": str(exc),
                "partial_chunks": extract_citations(exc.partial_chunks),
                "request_id": exc.request_id,
            },
        ) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Query failed: {exc}") from exc

    return QueryResponse(
        answer=result.answer,
        citations=[Citation(**c) for c in result.citations],
        retrieval_loops=result.retrieval_loops,
        request_id=result.request_id,
    )


@router.post("/stream")
async def query_stream(body: QueryRequest) -> StreamingResponse:
    async def event_generator():
        try:
            async for event in run_query_stream(body.query, collection=body.collection):
                yield f"event: {event['event']}\ndata: {json.dumps(event['data'])}\n\n"
        except Exception as exc:
            payload = json.dumps({"code": "ERROR", "message": str(exc)})
            yield f"event: error\ndata: {payload}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
