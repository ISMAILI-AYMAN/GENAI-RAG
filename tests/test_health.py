"""Phase 0 health endpoint tests."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from sovereign_rag.api.main import app

HEADERS = {"X-API-Key": "dev-local-key"}


def test_health_ok() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_protected_route_requires_key() -> None:
    client = TestClient(app)
    response = client.get("/documents")
    assert response.status_code == 401


def test_protected_route_with_key() -> None:
    client = TestClient(app)
    with patch("sovereign_rag.api.routes.documents.list_documents", return_value=[]):
        response = client.get("/documents", headers=HEADERS)
    assert response.status_code == 200
