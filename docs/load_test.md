# Load Test

Run the automated harness:

```bash
python scripts/load_test.py
```

## Ingest concurrency

- 10 concurrent uploads — all must return `202` in &lt; 200ms (P95)

## Query concurrency

- 5 concurrent `POST /query/retrieve` — report P95 latency

## Retrieval KPI

```bash
python scripts/benchmark_retrieval.py
# Target P95 < 150ms prod, 200ms dev CPU embed
```
