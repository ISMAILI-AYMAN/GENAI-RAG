"""Qdrant payload schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ChunkPayload(BaseModel):
    """Enforced payload for every Qdrant point."""

    chunk_id: str
    content: str
    document_id: str
    filename: str
    page: int
    parent_header_id: str = ""
    header_chain: list[str] = Field(default_factory=list)
    chunk_index: int
    block_type: Literal["text", "table", "header"] = "text"
    ingest_task_id: str = ""
    ingested_at: datetime = Field(default_factory=datetime.utcnow)
