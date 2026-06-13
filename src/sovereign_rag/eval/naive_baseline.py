"""Naive baseline query path — dense-only top-5, no rerank, no Self-RAG."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from fastapi.concurrency import run_in_threadpool

from sovereign_rag.agents.generator import extract_citations, generate_answer
from sovereign_rag.config import get_settings
from sovereign_rag.retrieval.hybrid_search import SearchHit, dense_only_search


@dataclass
class BaselineResult:
    answer: str
    chunks: list[SearchHit]
    request_id: str


async def run_naive_baseline(query: str) -> BaselineResult:
    """Dense-only retrieval from documents_naive, direct generation."""
    settings = get_settings()
    request_id = str(uuid.uuid4())
    chunks = await run_in_threadpool(
        dense_only_search,
        query,
        5,
        settings.collection_naive,
    )
    answer = await generate_answer(query, chunks)
    return BaselineResult(
        answer=answer,
        chunks=chunks,
        request_id=request_id,
    )
