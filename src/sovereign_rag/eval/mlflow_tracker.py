"""MLflow experiment logging."""

from __future__ import annotations

import mlflow

from sovereign_rag.config import get_settings


def log_eval_run(run_name: str, metrics: dict[str, float], params: dict[str, str] | None = None) -> str:
    settings = get_settings()
    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    mlflow.set_experiment("sovereign-rag")
    with mlflow.start_run(run_name=run_name) as run:
        if params:
            mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        return run.info.run_id
