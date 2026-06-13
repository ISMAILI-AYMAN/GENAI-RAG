"""Layout-aware token-budget chunker."""

from __future__ import annotations

from dataclasses import dataclass

import tiktoken

from sovereign_rag.config import get_settings
from sovereign_rag.ingestion.parser.models import ParsedBlock

_ENCODER = tiktoken.get_encoding("cl100k_base")


@dataclass
class ChunkRecord:
    """Chunk ready for embedding."""

    content: str
    page: int
    parent_header_id: str
    header_chain: list[str]
    chunk_index: int
    block_type: str


def _count_tokens(text: str) -> int:
    return len(_ENCODER.encode(text))


def _prefix_headers(chain: list[str]) -> str:
    if not chain:
        return ""
    return "\n".join(f"## {h}" for h in chain) + "\n\n"


def chunk_blocks(blocks: list[ParsedBlock]) -> list[ChunkRecord]:
    """Split blocks into token-budget chunks; tables stay atomic."""
    settings = get_settings()
    max_tokens = settings.chunk_size_tokens
    overlap = settings.chunk_overlap_tokens
    chunks: list[ChunkRecord] = []
    buffer = ""
    buffer_meta: ParsedBlock | None = None
    chunk_index = 0

    def flush() -> None:
        nonlocal buffer, buffer_meta, chunk_index
        if not buffer.strip() or buffer_meta is None:
            return
        chunks.append(
            ChunkRecord(
                content=buffer.strip(),
                page=buffer_meta.page,
                parent_header_id=buffer_meta.parent_header_id,
                header_chain=list(buffer_meta.header_chain),
                chunk_index=chunk_index,
                block_type=buffer_meta.block_type,
            )
        )
        chunk_index += 1
        if overlap > 0 and buffer_meta.block_type != "table":
            tokens = _ENCODER.encode(buffer)
            buffer = _ENCODER.decode(tokens[-overlap:])
        else:
            buffer = ""
        buffer_meta = None

    for block in blocks:
        prefix = _prefix_headers(block.header_chain)
        body = block.content if block.block_type == "table" else block.content
        segment = f"{prefix}{body}".strip()

        if block.block_type == "table":
            flush()
            buffer = segment
            buffer_meta = block
            flush()
            continue

        if _count_tokens(segment) > max_tokens:
            flush()
            tokens = _ENCODER.encode(segment)
            start = 0
            while start < len(tokens):
                piece = _ENCODER.decode(tokens[start : start + max_tokens])
                buffer = piece
                buffer_meta = block
                flush()
                start += max_tokens - overlap
            continue

        candidate = f"{buffer}\n\n{segment}".strip() if buffer else segment
        if _count_tokens(candidate) <= max_tokens:
            buffer = candidate
            buffer_meta = block
        else:
            flush()
            buffer = segment
            buffer_meta = block

    flush()
    return chunks
