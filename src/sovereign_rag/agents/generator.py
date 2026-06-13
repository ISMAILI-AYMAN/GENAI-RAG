"""Grounded answer generation with citations."""

from __future__ import annotations

from collections.abc import AsyncIterator

from sovereign_rag.agents.ollama_client import ollama_chat, ollama_chat_stream
from sovereign_rag.retrieval.hybrid_search import SearchHit

SYSTEM_PROMPT = """You are a sovereign enterprise RAG assistant.
Answer ONLY using the provided context. Cite sources as [filename, p.N].
If context is insufficient, say so — do not invent facts."""


def _build_context(chunks: list[SearchHit]) -> str:
    return "\n\n---\n\n".join(
        f"[{c.filename}, p.{c.page}]\n{c.content}" for c in chunks
    )


async def generate_answer(query: str, chunks: list[SearchHit]) -> str:
    """Synchronous full answer."""
    context = _build_context(chunks)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"},
    ]
    result = await ollama_chat(messages, temperature=0.1)
    return result


async def stream_answer(query: str, chunks: list[SearchHit]) -> AsyncIterator[str]:
    """Token stream from Ollama."""
    context = _build_context(chunks)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"},
    ]
    async for token in ollama_chat_stream(messages, temperature=0.1):
        yield token


def extract_citations(chunks: list[SearchHit]) -> list[dict[str, str | int]]:
    return [
        {"filename": c.filename, "page": c.page, "chunk_id": c.chunk_id}
        for c in chunks
    ]
