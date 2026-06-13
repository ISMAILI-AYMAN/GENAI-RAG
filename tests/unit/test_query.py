"""Query endpoint tests with mocks."""

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from sovereign_rag.agents.orchestrator import InsufficientContextError, QueryResult
from sovereign_rag.api.main import app
from sovereign_rag.retrieval.hybrid_search import SearchHit

HEADERS = {"X-API-Key": "dev-local-key"}


def test_query_returns_answer() -> None:
    mock_result = QueryResult(
        answer="The part number is XK-9001-A.",
        citations=[{"filename": "manual.pdf", "page": 1, "chunk_id": "abc:0"}],
        chunks=[
            SearchHit(
                chunk_id="abc:0",
                content="Part number XK-9001-A",
                filename="manual.pdf",
                page=1,
                score=0.9,
            )
        ],
        retrieval_loops=1,
        request_id="req-1",
    )
    with patch("sovereign_rag.api.routes.query.run_query", new_callable=AsyncMock) as mock:
        mock.return_value = mock_result
        client = TestClient(app)
        resp = client.post("/query", json={"query": "part number?"}, headers=HEADERS)
    assert resp.status_code == 200
    assert "XK-9001-A" in resp.json()["answer"]


def test_query_insufficient_context_422() -> None:
    exc = InsufficientContextError("no context", [], "req-2")
    with patch("sovereign_rag.api.routes.query.run_query", new_callable=AsyncMock) as mock:
        mock.side_effect = exc
        client = TestClient(app)
        resp = client.post("/query", json={"query": "unknown?"}, headers=HEADERS)
    assert resp.status_code == 422
    assert resp.json()["detail"]["code"] == "INSUFFICIENT_CONTEXT"
