"""Self-RAG context sufficiency gate."""

from __future__ import annotations

from dataclasses import dataclass

from sovereign_rag.agents.ollama_client import ollama_json
from sovereign_rag.retrieval.hybrid_search import SearchHit


@dataclass
class GateResult:
    sufficient: bool
    reason: str
    missing: list[str]


async def verify_context(query: str, chunks: list[SearchHit]) -> GateResult:
    """Decide if retrieved chunks can answer the query."""
    if not chunks:
        return GateResult(sufficient=False, reason="No chunks retrieved", missing=["context"])

    context = "\n\n---\n\n".join(
        f"[{c.filename}, p.{c.page}]\n{c.content}" for c in chunks[:5]
    )
    try:
        data = await ollama_json(
            system=(
                'You verify RAG context sufficiency. Output JSON: '
                '{"sufficient": true/false, "reason": "...", "missing": ["..."]}'
            ),
            user=f"Query: {query}\n\nContext:\n{context}",
            temperature=0.0,
        )
        return GateResult(
            sufficient=bool(data.get("sufficient", False)),
            reason=str(data.get("reason", "")),
            missing=[str(m) for m in data.get("missing", [])],
        )
    except Exception:
        return GateResult(sufficient=False, reason="JSON gate parse failed", missing=["parse"])
