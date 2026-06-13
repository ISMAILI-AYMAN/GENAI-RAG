"""Pytest configuration."""

import os
import sys
from pathlib import Path

os.environ.setdefault("SOVEREIGN_MODE", "false")
os.environ.setdefault("RATE_LIMIT_PER_MINUTE", "0")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


import pytest


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> None:
    from sovereign_rag.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
