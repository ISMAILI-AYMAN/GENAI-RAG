"""Full Self-RAG query orchestrator."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from fastapi.concurrency import run_in_threadpool

from sovereign_rag.agents.fallback_search import fallback_search
from sovereign_rag.agents.generator import extract_citations, generate_answer, stream_answer
from sovereign_rag.agents.prompt_transform import transform_query
from sovereign_rag.agents.self_rag import verify_context
from sovereign_rag.config import get_settings
from sovereign_rag.logging import get_logger
from sovereign_rag.retrieval.hybrid_search import SearchHit
from sovereign_rag.retrieval.query_expansion import search_variants
from sovereign_rag.retrieval.reranker import rerank_hits

logger = get_logger(__name__)


class InsufficientContextError(Exception):
    def __init__(self, message: str, partial_chunks: list[SearchHit], request_id: str) -> None:
        super().__init__(message)
        self.partial_chunks = partial_chunks
        self.request_id = request_id


@dataclass
class QueryResult:
    answer: str
    citations: list[dict[str, str | int]]
    chunks: list[SearchHit]
    retrieval_loops: int
    request_id: str


async def _retrieve_and_rerank(
    query: str,
    variants: list[str] | None,
    collection: str | None,
) -> list[SearchHit]:
    if variants:
        merged = await run_in_threadpool(search_variants, variants, collection)
    else:
        merged = await run_in_threadpool(fallback_search, query, collection)
    return await run_in_threadpool(rerank_hits, query, merged)


async def run_query(query: str, collection: str | None = None) -> QueryResult:
    """Full Path B pipeline with Self-RAG gate."""
    settings = get_settings()
    request_id = str(uuid.uuid4())
    coll = collection or settings.collection_sovereign

    variants = await transform_query(query)
    chunks = await _retrieve_and_rerank(query, variants, coll)
    loops = 1

    gate = await verify_context(query, chunks)
    while not gate.sufficient and loops < settings.max_retrieval_loops:
        logger.info("self_rag_fallback", loop=loops, reason=gate.reason, request_id=request_id)
        chunks = await _retrieve_and_rerank(query, None, coll)
        loops += 1
        gate = await verify_context(query, chunks)

    if not gate.sufficient:
        raise InsufficientContextError(
            message=gate.reason or "Insufficient context after max retrieval loops",
            partial_chunks=chunks,
            request_id=request_id,
        )

    answer = await generate_answer(query, chunks)
    return QueryResult(
        answer=answer,
        citations=extract_citations(chunks),
        chunks=chunks,
        retrieval_loops=loops,
        request_id=request_id,
    )


async def run_query_stream(query: str, collection: str | None = None):
    """Yield SSE event dicts for streaming response."""
    settings = get_settings()
    request_id = str(uuid.uuid4())
    coll = collection or settings.collection_sovereign

    variants = await transform_query(query)
    chunks = await _retrieve_and_rerank(query, variants, coll)
    loops = 1

    gate = await verify_context(query, chunks)
    while not gate.sufficient and loops < settings.max_retrieval_loops:
        chunks = await _retrieve_and_rerank(query, None, coll)
        loops += 1
        gate = await verify_context(query, chunks)

    if not gate.sufficient:
        yield {
            "event": "error",
            "data": {
                "code": "INSUFFICIENT_CONTEXT",
                "message": gate.reason,
                "partial_chunks": extract_citations(chunks),
                "request_id": request_id,
            },
        }
        return

    yield {
        "event": "meta",
        "data": {
            "request_id": request_id,
            "chunks": extract_citations(chunks),
            "retrieval_loops": loops,
        },
    }

    async for token in stream_answer(query, chunks):
        yield {"event": "token", "data": {"t": token}}

    yield {
        "event": "done",
        "data": {
            "citations": extract_citations(chunks),
            "retrieval_loops": loops,
            "request_id": request_id,
        },
    }
