"""Evaluation API routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter

from sovereign_rag.api.schemas import EvalRunResponse
from sovereign_rag.workers.celery_app import celery_app
from sovereign_rag.workers.state import set_task_status

router = APIRouter(prefix="/eval", tags=["eval"])

EVAL_TASK = "sovereign_rag.workers.tasks.run_evaluation.run_evaluation"


@router.post("/run", status_code=202, response_model=EvalRunResponse)
async def trigger_eval(run_name: str = "manual") -> EvalRunResponse:
    task_id = str(uuid.uuid4())
    set_task_status(task_id, status="pending", stage="eval", run_name=run_name)
    celery_app.send_task(
        EVAL_TASK,
        kwargs={"task_id": task_id, "run_name": run_name},
        queue="eval",
        task_id=task_id,
    )
    return EvalRunResponse(task_id=task_id, run_name=run_name)
