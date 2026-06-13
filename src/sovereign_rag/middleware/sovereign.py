"""Air-gap enforcement — offline env vars and external network probe."""

from __future__ import annotations

import os

import httpx

from sovereign_rag.config import get_settings
from sovereign_rag.logging import get_logger

logger = get_logger(__name__)


def apply_sovereign_env() -> None:
    """Set offline flags when sovereign mode is enabled."""
    settings = get_settings()
    if not settings.sovereign_mode:
        return
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HOME"] = settings.hf_home
    os.environ["FASTEMBED_CACHE_PATH"] = settings.fastembed_cache_path
    logger.info("sovereign_mode_enabled", hf_home=settings.hf_home)


async def verify_no_external_network() -> bool:
    """Return True if external network is unreachable (expected in air-gap)."""
    if not get_settings().sovereign_mode:
        return True
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            await client.get("https://example.com")
        logger.warning("sovereign_violation_external_reachable")
        return False
    except (httpx.HTTPError, OSError):
        return True
