"""Sovereign RAG API entrypoint."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sovereign_rag.api.routes import documents, eval, health, ingest, query
from sovereign_rag.logging import configure_logging, get_logger
from sovereign_rag.middleware.auth import verify_api_key
from sovereign_rag.middleware.rate_limit import add_rate_limit_middleware
from sovereign_rag.middleware.sovereign import apply_sovereign_env, verify_no_external_network
from sovereign_rag.middleware.http_guard import install_sovereign_http_guard
from sovereign_rag.storage.collections import init_all_collections
from sovereign_rag.storage.qdrant_client import get_qdrant_client

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    apply_sovereign_env()
    if not await verify_no_external_network():
        raise RuntimeError(
            "Sovereign mode violation: external network reachable. "
            "Disable outbound internet or set SOVEREIGN_MODE=false for development."
        )
    install_sovereign_http_guard()
    try:
        init_all_collections(get_qdrant_client())
        logger.info("startup_complete")
    except Exception as exc:
        logger.warning("startup_partial", error=str(exc))
    yield


app = FastAPI(
    title="Sovereign RAG API",
    version="0.1.0",
    lifespan=lifespan,
    dependencies=[Depends(verify_api_key)],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:80", "http://localhost"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
add_rate_limit_middleware(app)

app.include_router(health.router)
app.include_router(ingest.router)
app.include_router(documents.router)
app.include_router(query.router)
app.include_router(eval.router)
