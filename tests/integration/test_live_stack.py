"""Integration tests — require running Docker stack.

Run with: INTEGRATION_TEST=1 pytest tests/integration -v
"""

from __future__ import annotations

import os

import httpx
import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("INTEGRATION_TEST") != "1",
    reason="Set INTEGRATION_TEST=1 to run against live stack",
)

API_URL = os.getenv("INTEGRATION_API_URL", "http://localhost:8000")
API_KEY = os.getenv("API_KEY", "dev-local-key")
HEADERS = {"X-API-Key": API_KEY}


def test_health_live() -> None:
    resp = httpx.get(f"{API_URL}/health", timeout=5.0)
    assert resp.status_code == 200


def test_ready_live() -> None:
    resp = httpx.get(f"{API_URL}/ready", headers=HEADERS, timeout=10.0)
    assert resp.status_code in (200, 503)


def test_documents_list_live() -> None:
    resp = httpx.get(f"{API_URL}/documents", headers=HEADERS, timeout=10.0)
    assert resp.status_code == 200
    assert "documents" in resp.json()
