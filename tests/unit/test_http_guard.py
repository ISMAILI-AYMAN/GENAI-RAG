"""HTTP guard tests."""

import os

import httpx
import pytest

from sovereign_rag.config import get_settings
from sovereign_rag.middleware.http_guard import SovereignHTTPViolation, host_allowed, install_sovereign_http_guard


@pytest.fixture
def sovereign_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SOVEREIGN_MODE", "true")
    get_settings.cache_clear()
    install_sovereign_http_guard()
    yield
    get_settings.cache_clear()
    httpx.AsyncClient.request = httpx.AsyncClient.request  # reset not trivial; tests use fresh process scope


def test_host_allowed_internal() -> None:
    assert host_allowed("http://qdrant:6333/collections")
    assert host_allowed("http://host.docker.internal:11434/api/tags")
    assert not host_allowed("https://example.com")


def test_guard_blocks_external(sovereign_guard: None) -> None:
    with pytest.raises(SovereignHTTPViolation):
        httpx.get("https://example.com", timeout=1.0)
