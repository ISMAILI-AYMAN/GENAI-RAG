"""Retrieve endpoint validation tests."""

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from sovereign_rag.api.main import app
from sovereign_rag.retrieval.hybrid_search import SearchHit
from sovereign_rag.retrieval.service import RetrievalResult


HEADERS = {"X-API-Key": "dev-local-key"}


def test_retrieve_returns_chunks() -> None:
    mock_result = RetrievalResult(
        chunks=[
            SearchHit(
                chunk_id="abc:0",
                content="Part number XK-9001-A",
                filename="manual.pdf",
                page=1,
                score=0.92,
                document_id="abc",
            )
        ],
        latency_ms={"embed": 50, "qdrant": 30, "rerank": 20, "total": 100},
    )

    with patch("sovereign_rag.api.routes.query.retrieve", new_callable=AsyncMock) as mock_retrieve:
        mock_retrieve.return_value = mock_result
        client = TestClient(app)
        response = client.post("/query/retrieve", json={"query": "XK-9001-A"}, headers=HEADERS)

    assert response.status_code == 200
    data = response.json()
    assert data["chunks"][0]["content"] == "Part number XK-9001-A"
    assert data["latency_ms"]["total"] == 100


def test_retrieve_rejects_empty_query() -> None:
    client = TestClient(app)
    response = client.post("/query/retrieve", json={"query": ""}, headers=HEADERS)
    assert response.status_code == 422
