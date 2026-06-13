"""Naive char-split chunker — 256-token windows, no layout awareness."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import fitz
import tiktoken

from sovereign_rag.config import get_settings
from sovereign_rag.ingestion.chunker import ChunkRecord

_ENCODER = tiktoken.get_encoding("cl100k_base")


def _count_tokens(text: str) -> int:
    return len(_ENCODER.encode(text))


def _split_text(text: str, max_tokens: int) -> list[str]:
    tokens = _ENCODER.encode(text)
    if not tokens:
        return []
    pieces: list[str] = []
    start = 0
    while start < len(tokens):
        piece = _ENCODER.decode(tokens[start : start + max_tokens])
        if piece.strip():
            pieces.append(piece.strip())
        start += max_tokens
    return pieces


def naive_chunk_pdf(file_path: str) -> list[ChunkRecord]:
    """Split each page into fixed 256-token chunks (baseline eval pipeline)."""
    settings = get_settings()
    max_tokens = settings.naive_chunk_size_tokens
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    chunks: list[ChunkRecord] = []
    chunk_index = 0

    with fitz.open(str(path)) as doc:
        for page_index in range(len(doc)):
            page_num = page_index + 1
            text = doc[page_index].get_text()
            for piece in _split_text(text, max_tokens):
                chunks.append(
                    ChunkRecord(
                        content=piece,
                        page=page_num,
                        parent_header_id="",
                        header_chain=[],
                        chunk_index=chunk_index,
                        block_type="text",
                    )
                )
                chunk_index += 1

    return chunks
