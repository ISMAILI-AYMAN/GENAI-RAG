"""DeepEval RAG Triad runner — naive vs sovereign A/B arms."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from deepeval.metrics import (
    AnswerRelevancyMetric,
    ContextualRecallMetric,
    ContextualRelevancyMetric,
    FaithfulnessMetric,
)
from deepeval.test_case import LLMTestCase

from sovereign_rag.agents.orchestrator import run_query
from sovereign_rag.eval.metrics import hallucination_reduction_pct
from sovereign_rag.eval.naive_baseline import run_naive_baseline
from sovereign_rag.eval.ollama_judge import OllamaJudge
from sovereign_rag.logging import get_logger

logger = get_logger(__name__)

PipelineArm = Literal["naive_baseline", "sovereign_full"]


@dataclass
class EvalRecord:
    question: str
    reference_answer: str
    expected_pages: list[int]
    expected_filenames: list[str]


@dataclass
class EvalScores:
    faithfulness: float
    contextual_relevancy: float
    answer_relevancy: float
    contextual_recall: float


def load_golden_dataset(path: Path) -> list[EvalRecord]:
    records: list[EvalRecord] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        records.append(
            EvalRecord(
                question=row["question"],
                reference_answer=row.get("reference_answer", ""),
                expected_pages=row.get("expected_pages", []),
                expected_filenames=row.get("expected_filenames", []),
            )
        )
    return records


async def _run_arm(record: EvalRecord, arm: PipelineArm) -> tuple[str, str]:
    if arm == "naive_baseline":
        result = await run_naive_baseline(record.question)
    else:
        result = await run_query(record.question)
    context = "\n".join(c.content for c in result.chunks)
    return result.answer, context


def _measure_scores(answer: str, context: str, record: EvalRecord, judge: OllamaJudge) -> EvalScores:
    test_case = LLMTestCase(
        input=record.question,
        actual_output=answer,
        retrieval_context=[context] if context else [],
        expected_output=record.reference_answer,
    )

    faith = FaithfulnessMetric(model=judge, threshold=0.5)
    ctx_rel = ContextualRelevancyMetric(model=judge, threshold=0.5)
    ans_rel = AnswerRelevancyMetric(model=judge, threshold=0.5)
    ctx_rec = ContextualRecallMetric(model=judge, threshold=0.5)

    faith.measure(test_case)
    ctx_rel.measure(test_case)
    ans_rel.measure(test_case)
    ctx_rec.measure(test_case)

    return EvalScores(
        faithfulness=faith.score or 0.0,
        contextual_relevancy=ctx_rel.score or 0.0,
        answer_relevancy=ans_rel.score or 0.0,
        contextual_recall=ctx_rec.score or 0.0,
    )


async def run_arm_eval(dataset_path: Path, arm: PipelineArm) -> dict[str, float]:
    """Evaluate one pipeline arm across the golden dataset."""
    judge = OllamaJudge()
    records = load_golden_dataset(dataset_path)
    if not records:
        return {}

    totals = {
        "faithfulness": 0.0,
        "contextual_relevancy": 0.0,
        "answer_relevancy": 0.0,
        "contextual_recall": 0.0,
    }
    faith_scores: list[float] = []

    for record in records:
        answer, context = await _run_arm(record, arm)
        scores = await asyncio.to_thread(_measure_scores, answer, context, record, judge)
        faith_scores.append(scores.faithfulness)
        for key in totals:
            totals[key] += getattr(scores, key)
        logger.info("eval_record_done", arm=arm, question=record.question[:50])

    n = len(records)
    metrics = {k: round(v / n, 4) for k, v in totals.items()}
    metrics["faithfulness_scores"] = faith_scores  # type: ignore[assignment]
    return metrics


async def run_ab_eval(dataset_path: Path) -> dict[str, float | str]:
    """Run naive vs sovereign A/B eval and compute hallucination reduction."""
    naive = await run_arm_eval(dataset_path, "naive_baseline")
    sovereign = await run_arm_eval(dataset_path, "sovereign_full")

    naive_faith = naive.pop("faithfulness_scores", [])  # type: ignore[misc]
    sovereign_faith = sovereign.pop("faithfulness_scores", [])  # type: ignore[misc]

    reduction = hallucination_reduction_pct(naive_faith, sovereign_faith)

    result: dict[str, float | str] = {
        "hallucination_reduction_pct": reduction,
        "naive_faithfulness": float(naive.get("faithfulness", 0.0)),
        "sovereign_faithfulness": float(sovereign.get("faithfulness", 0.0)),
    }
    for key, value in naive.items():
        result[f"naive_{key}"] = value
    for key, value in sovereign.items():
        result[f"sovereign_{key}"] = value
    return result


async def run_eval_suite(dataset_path: Path) -> dict[str, float | str]:
    """Backward-compatible entry — runs full A/B suite."""
    return await run_ab_eval(dataset_path)
