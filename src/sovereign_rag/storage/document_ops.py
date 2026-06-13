"""Qdrant document-level operations (no ML deps)."""

from __future__ import annotations

from qdrant_client.http import models

from sovereign_rag.config import get_settings
from sovereign_rag.storage.qdrant_client import get_qdrant_client


def delete_document_points(document_id: str, collection: str | None = None) -> None:
    settings = get_settings()
    client = get_qdrant_client()
    coll = collection or settings.collection_sovereign
    client.delete(
        collection_name=coll,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_id",
                        match=models.MatchValue(value=document_id),
                    )
                ]
            )
        ),
    )
