"""Qdrant client helpers."""

from __future__ import annotations

from qdrant_client import QdrantClient

from sovereign_rag.config import get_settings


def get_qdrant_client() -> QdrantClient:
    """Return a Qdrant client from settings."""
    settings = get_settings()
    return QdrantClient(url=settings.qdrant_url)
