# Sovereign Enterprise RAG — Architecture

See [PROJECT.MD](../PROJECT.MD) for the full engineering specification. This document summarizes the runtime architecture for operators and contributors.

## System overview

```mermaid
flowchart TB
    subgraph ingress [Ingress]
        ST[Streamlit dev]
        NG[nginx + React prod]
        API[FastAPI API]
    end

    subgraph workers [Celery Workers]
        WI[worker-ingest]
        WE[worker-eval]
    end

    subgraph storage [Storage Backbone]
        R[(Redis DB0/1/2)]
        Q[(Qdrant)]
        OL[Ollama]
        ML[MLflow]
    end

    ST --> API
    NG --> API
    API --> R
    API --> Q
    API --> OL
    WI --> R
    WI --> Q
    WE --> Q
    WE --> OL
    WE --> ML
```

## Dual collections

| Collection | Chunking | Retrieval | Purpose |
|------------|----------|-----------|---------|
| `documents_sovereign` | Layout-aware 1024 tokens | Hybrid RRF + rerank + Self-RAG | Production Q&A |
| `documents_naive` | Char-split 256 tokens | Dense-only top-5, no Self-RAG | Eval baseline |

Every ingest populates **both** collections for A/B comparison.

## Query paths

### Path A — `/query/retrieve` (KPI path)

```
Query → CPU BGE embed → Qdrant hybrid prefetch + RRF → CPU rerank → JSON
```

Target P95 &lt; 150ms (prod), 200ms (dev CPU embed).

### Path B — `/query` and `/query/stream`

```
Query → Ollama transform (3 variants) → 3× hybrid search → cross-variant RRF
     → rerank top-10 → Self-RAG gate → generate (or fallback loop)
     → 422 INSUFFICIENT_CONTEXT after 2 loops
```

## Ingestion pipeline

1. `POST /ingest` validates PDF, atomic save, enqueue Celery task (`202`).
2. `worker-ingest`: PyMuPDF parse → sovereign chunk → naive chunk → embed → dual upsert.
3. Progress in Redis DB2: parsing → chunking → embedding → upserting → completed.

## Evaluation harness

- **Dataset:** `src/sovereign_rag/eval/datasets/golden_qa.jsonl` (25 Q&A pairs).
- **Arms:** `naive_baseline` vs `sovereign_full`.
- **Metrics:** RAG Triad (DeepEval) + `hallucination_reduction_pct`.
- **Trigger:** `POST /eval/run` or `python scripts/run_eval_suite.py`.
- **Seed corpus:** `python scripts/seed_eval_corpus.py`.

## Sovereign mode

When `SOVEREIGN_MODE=true`:

- `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`
- Startup fails if external network probe succeeds
- httpx outbound requests blocked outside allowlist (redis, qdrant, ollama, mlflow, internal hosts)

## Networks

| Network | Services |
|---------|----------|
| `ingress` | api, mlflow, streamlit, nginx+react |
| `storage_backbone` | redis, qdrant, workers, ollama (prod) |

## GPU policy (RTX 3070 8GB)

| Component | Dev | Prod |
|-----------|-----|------|
| Ollama | Host GPU | Container GPU |
| Ingest embeddings | CPU | GPU (concurrency=1) |
| Query embed/rerank | CPU | CPU |

## Production ingress

- nginx serves React SPA on port 80
- `/api/*` proxied to FastAPI with SSE buffering disabled
- `X-API-Key` required on all routes except `/health`
- Rate limit: 60 req/min per IP on `/query`, `/ingest`, `/eval`

## Key scripts

| Script | Purpose |
|--------|---------|
| `scripts/pull_models.sh` | Prefetch Ollama + HF models for air-gap |
| `scripts/seed_eval_corpus.py` | Ingest eval PDFs into both collections |
| `scripts/benchmark_retrieval.py` | Retrieval P95 benchmark |
| `scripts/load_test.py` | Ingest + query concurrency test |
| `scripts/verify_airgap.py` | External network probe |
