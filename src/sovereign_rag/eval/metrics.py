"""Evaluation metric helpers."""

from __future__ import annotations


def hallucination_rate(faithfulness_scores: list[float]) -> float:
    """Rate = 1 - mean(faithfulness)."""
    if not faithfulness_scores:
        return 0.0
    mean_faith = sum(faithfulness_scores) / len(faithfulness_scores)
    return 1.0 - mean_faith


def hallucination_reduction_pct(
    naive_faithfulness_scores: list[float],
    sovereign_faithfulness_scores: list[float],
) -> float:
    """35% KPI formula from PROJECT.MD."""
    naive_rate = hallucination_rate(naive_faithfulness_scores)
    sovereign_rate = hallucination_rate(sovereign_faithfulness_scores)
    if naive_rate <= 0:
        return 0.0
    return round((naive_rate - sovereign_rate) / naive_rate * 100, 2)
