"""Benchmark retrieval latency — KPI gate."""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import time
from pathlib import Path

from sovereign_rag.retrieval.service import retrieve

DEFAULT_QUERIES = [
    "torque specification",
    "part number XK-9001-A",
    "crash test metrics",
    "LS-DYNA simulation setup",
    "error code E-4421",
    "Young's modulus material properties",
    "bracket assembly procedure",
    "Nastran solver configuration",
    "safety factor calculation",
    "welding specification",
]


async def run_benchmark(queries: list[str], outfile: Path) -> dict:
    totals: list[int] = []
    embeds: list[int] = []
    qdrants: list[int] = []
    reranks: list[int] = []

    for q in queries:
        t0 = time.perf_counter()
        result = await retrieve(q)
        totals.append(int((time.perf_counter() - t0) * 1000))
        embeds.append(result.latency_ms.get("embed", 0))
        qdrants.append(result.latency_ms.get("qdrant", 0))
        reranks.append(result.latency_ms.get("rerank", 0))

    def pct(data: list[int], p: float) -> int:
        if not data:
            return 0
        sorted_data = sorted(data)
        idx = int(len(sorted_data) * p)
        return sorted_data[min(idx, len(sorted_data) - 1)]

    report = {
        "query_count": len(queries),
        "total_ms": {"p50": pct(totals, 0.5), "p95": pct(totals, 0.95), "mean": int(statistics.mean(totals))},
        "embed_ms": {"p50": pct(embeds, 0.5), "p95": pct(embeds, 0.95)},
        "qdrant_ms": {"p50": pct(qdrants, 0.5), "p95": pct(qdrants, 0.95)},
        "rerank_ms": {"p50": pct(reranks, 0.5), "p95": pct(reranks, 0.95)},
        "kpi_target_p95_ms": 150,
        "dev_allowance_p95_ms": 200,
    }

    outfile.parent.mkdir(parents=True, exist_ok=True)
    outfile.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark /query/retrieve latency")
    parser.add_argument("--output", default="data/benchmarks/retrieval.json")
    parser.add_argument("--queries", nargs="*", default=DEFAULT_QUERIES)
    args = parser.parse_args()

    report = asyncio.run(run_benchmark(args.queries, Path(args.output)))
    print(json.dumps(report, indent=2))
    p95 = report["total_ms"]["p95"]
    if p95 <= report["kpi_target_p95_ms"]:
        print(f"PASS: P95 {p95}ms <= {report['kpi_target_p95_ms']}ms")
        return 0
    if p95 <= report["dev_allowance_p95_ms"]:
        print(f"WARN: P95 {p95}ms within dev allowance {report['dev_allowance_p95_ms']}ms")
        return 0
    print(f"FAIL: P95 {p95}ms exceeds dev allowance")
    return 1


if __name__ == "__main__":
    sys.exit(main())
