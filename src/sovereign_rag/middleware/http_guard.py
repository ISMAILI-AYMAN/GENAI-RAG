"""Patch httpx to block outbound requests outside sovereign allowlist."""

from __future__ import annotations

from typing import Final
from urllib.parse import urlparse

import httpx

from sovereign_rag.config import get_settings
from sovereign_rag.logging import get_logger

logger = get_logger(__name__)

ALLOWED_HOSTS: Final[frozenset[str]] = frozenset(
    {
        "redis",
        "qdrant",
        "ollama",
        "mlflow",
        "host.docker.internal",
        "localhost",
        "127.0.0.1",
        "api",
        "worker-ingest",
        "worker-eval",
    }
)

_INSTALLED = False
_ORIGINAL_ASYNC_REQUEST = None
_ORIGINAL_SYNC_REQUEST = None


class SovereignHTTPViolation(Exception):
    """Raised when an outbound HTTP request violates air-gap policy."""


def host_allowed(url: str | httpx.URL) -> bool:
    host = urlparse(str(url)).hostname or ""
    return host in ALLOWED_HOSTS


def _guard_request(url: httpx.URL) -> None:
    if get_settings().sovereign_mode and not host_allowed(url):
        raise SovereignHTTPViolation(f"Outbound HTTP blocked in sovereign mode: {url}")


def install_sovereign_http_guard() -> None:
    """Monkey-patch httpx clients to enforce host allowlist."""
    global _INSTALLED, _ORIGINAL_ASYNC_REQUEST, _ORIGINAL_SYNC_REQUEST
    if _INSTALLED or not get_settings().sovereign_mode:
        return

    _ORIGINAL_ASYNC_REQUEST = httpx.AsyncClient.request
    _ORIGINAL_SYNC_REQUEST = httpx.Client.request

    async def guarded_async_request(self, method, url, *args, **kwargs):  # type: ignore[no-untyped-def]
        _guard_request(httpx.URL(str(url)))
        return await _ORIGINAL_ASYNC_REQUEST(self, method, url, *args, **kwargs)

    def guarded_sync_request(self, method, url, *args, **kwargs):  # type: ignore[no-untyped-def]
        _guard_request(httpx.URL(str(url)))
        return _ORIGINAL_SYNC_REQUEST(self, method, url, *args, **kwargs)

    httpx.AsyncClient.request = guarded_async_request  # type: ignore[method-assign]
    httpx.Client.request = guarded_sync_request  # type: ignore[method-assign]
    _INSTALLED = True
    logger.info("sovereign_http_guard_installed")
