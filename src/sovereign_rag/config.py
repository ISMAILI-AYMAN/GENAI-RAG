"""Application configuration via environment variables."""

from __future__ import annotations

from functools import lru_cache
from typing import Final

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DENSE_VECTOR_SIZE: Final[int] = 1024


class Settings(BaseSettings):
    """Central configuration — all paths and model names env-driven."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    sovereign_mode: bool = True
    api_key: str = "dev-local-key"

    redis_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/1"
    redis_status_db: int = 2
    qdrant_url: str = "http://qdrant:6333"
    ollama_host: str = "http://host.docker.internal:11434"
    mlflow_tracking_uri: str = "http://mlflow:5000"

    hf_home: str = "/models/huggingface"
    fastembed_cache_path: str = "/models/fastembed"
    embedding_device: str = "cpu"
    dense_model: str = "BAAI/bge-large-en-v1.5"
    sparse_model: str = "Qdrant/bm25"
    rerank_model: str = "BAAI/bge-reranker-base"
    ollama_model: str = "qwen2.5-coder:3b"

    chunk_size_tokens: int = 1024
    chunk_overlap_tokens: int = 128
    naive_chunk_size_tokens: int = 256
    max_upload_bytes: int = 2_147_483_648
    collection_sovereign: str = "documents_sovereign"
    collection_naive: str = "documents_naive"
    upload_dir: str = "/data/uploads"

    hybrid_prefetch_limit: int = 20
    rrf_k: int = 60
    rerank_top_n: int = 10
    rerank_return_k: int = 5
    fallback_prefetch_limit: int = 40

    ollama_timeout_s: int = 60
    query_timeout_s: int = 120
    max_retrieval_loops: int = 2

    celery_ingest_queue: str = Field(default="ingest")
    celery_eval_queue: str = Field(default="eval")

    rate_limit_per_minute: int = 60


@lru_cache
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
