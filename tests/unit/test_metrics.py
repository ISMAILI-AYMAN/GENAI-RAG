"""Unit tests for eval metrics."""

import pytest

from sovereign_rag.eval.metrics import hallucination_reduction_pct, hallucination_rate


def test_hallucination_rate() -> None:
    assert hallucination_rate([0.8, 0.6]) == pytest.approx(0.3)


def test_reduction_pct_35_percent_case() -> None:
    # naive faith 0.5 → rate 0.5; sovereign faith 0.825 → rate 0.175
    # reduction = (0.5 - 0.175) / 0.5 * 100 = 65%
    naive = [0.5, 0.5]
    sovereign = [0.825, 0.825]
    assert hallucination_reduction_pct(naive, sovereign) == 65.0


def test_reduction_pct_zero_naive_rate() -> None:
    assert hallucination_reduction_pct([1.0, 1.0], [0.5, 0.5]) == 0.0
