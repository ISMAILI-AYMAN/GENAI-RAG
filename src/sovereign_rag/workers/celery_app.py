"""Celery application configuration."""

from __future__ import annotations

from celery import Celery

from sovereign_rag.config import get_settings

settings = get_settings()

celery_app = Celery(
    "sovereign_rag",
    broker=settings.redis_url,
    backend=settings.celery_result_backend,
    include=[
        "sovereign_rag.workers.tasks.ping",
        "sovereign_rag.workers.tasks.ingest_document",
        "sovereign_rag.workers.tasks.run_evaluation",
    ],
)

celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "sovereign_rag.workers.tasks.ingest_document.*": {"queue": settings.celery_ingest_queue},
        "sovereign_rag.workers.tasks.run_evaluation.*": {"queue": settings.celery_eval_queue},
        "sovereign_rag.workers.tasks.ping.*": {"queue": settings.celery_ingest_queue},
    },
)
