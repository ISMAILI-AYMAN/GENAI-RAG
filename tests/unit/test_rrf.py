"""RRF merge unit tests."""

from sovereign_rag.retrieval.rrf import reciprocal_rank_fusion


def test_rrf_promotes_consensus() -> None:
    lists = [
        ["a", "b", "c"],
        ["b", "a", "d"],
        ["b", "e", "f"],
    ]
    fused = reciprocal_rank_fusion(lists, k=60)
    top_ids = [item[0] for item in fused[:2]]
    assert top_ids[0] == "b"


def test_rrf_single_list_preserves_order() -> None:
    fused = reciprocal_rank_fusion([["x", "y", "z"]], k=60)
    assert [item[0] for item in fused] == ["x", "y", "z"]
