#!/usr/bin/env python3
"""Load test harness for ingest and query endpoints."""

from __future__ import annotations

import argparse
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = int(len(ordered) * pct / 100)
    return ordered[min(idx, len(ordered) - 1)]


def _write_sample_pdf(path: Path) -> None:
    import fitz

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Sample Engineering Manual", fontsize=16)
    page.insert_text((72, 120), "Part number: XK-9001-A", fontsize=11)
    page.insert_text((72, 150), "Torque spec: 45 Nm", fontsize=11)
    doc.save(path)
    doc.close()


def ingest_once(api_url: str, api_key: str, pdf_path: Path) -> float:
    headers = {"X-API-Key": api_key}
    start = time.perf_counter()
    with pdf_path.open("rb") as handle:
        resp = httpx.post(
            f"{api_url}/ingest",
            files={"file": (pdf_path.name, handle, "application/pdf")},
            headers=headers,
            timeout=30.0,
        )
    elapsed_ms = (time.perf_counter() - start) * 1000
    resp.raise_for_status()
    if resp.status_code != 202:
        raise RuntimeError(f"Expected 202, got {resp.status_code}")
    return elapsed_ms


def query_once(api_url: str, api_key: str, question: str) -> float:
    headers = {"X-API-Key": api_key}
    start = time.perf_counter()
    resp = httpx.post(
        f"{api_url}/query/retrieve",
        json={"query": question},
        headers=headers,
        timeout=60.0,
    )
    elapsed_ms = (time.perf_counter() - start) * 1000
    resp.raise_for_status()
    return elapsed_ms


def run_ingest_load(api_url: str, api_key: str, concurrency: int, pdf_path: Path) -> None:
    latencies: list[float] = []
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = [pool.submit(ingest_once, api_url, api_key, pdf_path) for _ in range(concurrency)]
        for future in as_completed(futures):
            latencies.append(future.result())

    print(f"Ingest concurrency={concurrency}")
    print(f"  mean={statistics.mean(latencies):.1f}ms p95={_percentile(latencies, 95):.1f}ms")
    assert _percentile(latencies, 95) < 200, "Ingest P95 exceeded 200ms acceptance threshold"


def run_query_load(api_url: str, api_key: str, concurrency: int) -> None:
    latencies: list[float] = []
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = [
            pool.submit(query_once, api_url, api_key, "What is the torque specification?")
            for _ in range(concurrency)
        ]
        for future in as_completed(futures):
            latencies.append(future.result())

    print(f"Retrieve concurrency={concurrency}")
    print(f"  mean={statistics.mean(latencies):.1f}ms p95={_percentile(latencies, 95):.1f}ms")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument("--api-key", default="dev-local-key")
    parser.add_argument("--ingest-concurrency", type=int, default=10)
    parser.add_argument("--query-concurrency", type=int, default=5)
    args = parser.parse_args()

    pdf_path = Path("data/load_test_sample.pdf")
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    _write_sample_pdf(pdf_path)

    run_ingest_load(args.api_url, args.api_key, args.ingest_concurrency, pdf_path)
    run_query_load(args.api_url, args.api_key, args.query_concurrency)
    print("Load test complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
