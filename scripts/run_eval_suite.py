#!/usr/bin/env python3
"""Run A/B DeepEval suite and log to MLflow."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from sovereign_rag.eval.deepeval_runner import run_ab_eval
from sovereign_rag.eval.mlflow_tracker import log_eval_run

DATASET = Path(__file__).resolve().parents[1] / "src" / "sovereign_rag" / "eval" / "datasets" / "golden_qa.jsonl"


async def main() -> int:
    metrics = await run_ab_eval(DATASET)
    if not metrics:
        print("No eval records")
        return 1
    numeric = {k: float(v) for k, v in metrics.items() if isinstance(v, (int, float))}
    run_id = log_eval_run("cli_ab_eval", numeric, params={"pipeline": "ab_naive_vs_sovereign"})
    print("Metrics:", metrics)
    print("MLflow run:", run_id)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
