"""Prompt transformation — 3 engineering query variants."""

from __future__ import annotations

from sovereign_rag.agents.ollama_client import ollama_json


async def transform_query(query: str) -> list[str]:
    """Expand user query into 3 search variants."""
    data = await ollama_json(
        system=(
            "You expand engineering search queries. Output JSON: "
            '{"variants": ["...", "...", "..."]}'
        ),
        user=f"Original query: {query}",
        temperature=0.3,
    )
    variants = data.get("variants", [])
    if not isinstance(variants, list) or len(variants) < 1:
        return [query, query, query]
    cleaned = [str(v).strip() for v in variants if str(v).strip()]
    while len(cleaned) < 3:
        cleaned.append(query)
    return cleaned[:3]
