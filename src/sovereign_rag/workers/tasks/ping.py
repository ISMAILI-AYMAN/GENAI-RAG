"""Diagnostic Celery tasks."""

from __future__ import annotations

from sovereign_rag.workers.celery_app import celery_app


@celery_app.task(name="sovereign_rag.workers.tasks.ping.ping")
def ping() -> str:
    """Health-check task for Celery workers."""
    return "pong"
