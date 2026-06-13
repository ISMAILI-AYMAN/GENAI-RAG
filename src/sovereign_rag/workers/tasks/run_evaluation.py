"""Evaluation Celery task."""

from __future__ import annotations

import asyncio
from pathlib import Path

from sovereign_rag.eval.mlflow_tracker import log_eval_run
from sovereign_rag.logging import configure_logging, get_logger
from sovereign_rag.middleware.http_guard import install_sovereign_http_guard
from sovereign_rag.middleware.sovereign import apply_sovereign_env
from sovereign_rag.workers.celery_app import celery_app
from sovereign_rag.workers.state import set_task_status

logger = get_logger(__name__)

DATASET = Path(__file__).resolve().parents[2] / "eval" / "datasets" / "golden_qa.jsonl"


@celery_app.task(name="sovereign_rag.workers.tasks.run_evaluation.run_evaluation", bind=True)
def run_evaluation(self, task_id: str, run_name: str = "manual") -> dict[str, object]:
    configure_logging()
    apply_sovereign_env()
    install_sovereign_http_guard()
    set_task_status(task_id, status="running", stage="eval", run_name=run_name)

    try:
        from sovereign_rag.eval.deepeval_runner import run_ab_eval

        metrics = asyncio.run(run_ab_eval(DATASET))
        run_id = log_eval_run(
            run_name=run_name,
            metrics={k: float(v) for k, v in metrics.items() if isinstance(v, (int, float))},
            params={
                "pipeline": "ab_naive_vs_sovereign",
                "dataset": str(DATASET),
            },
        )
        set_task_status(
            task_id,
            status="completed",
            stage="eval",
            run_name=run_name,
            mlflow_run_id=run_id,
            hallucination_reduction_pct=str(metrics.get("hallucination_reduction_pct", 0)),
        )
        logger.info("eval_completed", metrics=metrics, run_id=run_id)
        return {"status": "completed", "metrics": metrics, "mlflow_run_id": run_id}
    except Exception as exc:
        set_task_status(task_id, status="failed", stage="eval", error=str(exc))
        logger.exception("eval_failed")
        raise
