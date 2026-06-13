# Sovereign Enterprise RAG

Air-gapped, event-driven multi-agent RAG pipeline for industrial technical documents.

See [PROJECT.MD](PROJECT.MD) for the full engineering specification.

## Prerequisites

- Docker Desktop (WSL2 backend on Windows)
- [Ollama](https://ollama.com) installed on host with model pulled:
  ```bash
  ollama pull qwen2.5-coder:3b
  ```

## Quick Start (Phase 0)

```bash
cp .env.example .env
make up
make health    # expect {"status": "ok"}
make ready     # all checks true once Ollama is running on host
```

**Services:**

| Service | URL |
|---------|-----|
| API | http://localhost:8000 |
| API docs | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| Streamlit (dev) | http://localhost:8501 |

## Phase 0 Checklist

- [ ] `docker compose --profile dev up` — all containers healthy
- [ ] `GET /health` → 200
- [ ] `GET /ready` → all checks `true` (requires host Ollama)
- [ ] Qdrant collections `documents_sovereign` and `documents_naive` exist
- [ ] Celery `worker-ingest` and `worker-eval` respond to ping

## Phase 1 — Ingestion

```bash
# Upload via API
curl -F "file=@manual.pdf" http://localhost:8000/ingest

# Poll status
curl http://localhost:8000/ingest/{task_id}

# List documents
curl http://localhost:8000/documents
```

Streamlit upload UI: http://localhost:8501

## Phase 2 — Retrieval

```bash
curl -X POST http://localhost:8000/query/retrieve \
  -H "Content-Type: application/json" \
  -d '{"query": "part number XK-9001-A"}'

python scripts/benchmark_retrieval.py
```

## Phase 3 — Full Q&A (Self-RAG)

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-local-key" \
  -d '{"query": "What is the torque specification?"}'
```

Streamlit chat tab: http://localhost:8501

## Phase 4 — Evaluation

```bash
curl -X POST http://localhost:8000/eval/run -H "X-API-Key: dev-local-key"
python scripts/run_eval_suite.py
```

MLflow UI: http://localhost:5000

## Phase 5 — Production

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml --profile prod up -d --build
# UI: http://localhost  |  API proxied at /api/*
```

See [docs/airgap_runbook.md](docs/airgap_runbook.md) and [docs/load_test.md](docs/load_test.md).

## Development

```bash
# Install locally (optional)
pip install -e ".[ml,eval,ui,dev]"

# Run tests
pytest
```

## Architecture

See [docs/architecture.md](docs/architecture.md) for diagrams and service topology.

- **Ingest:** FastAPI → Celery `worker-ingest` → dual upsert (`documents_sovereign` + `documents_naive`)
- **Query:** FastAPI → Qdrant hybrid RRF → cross-encoder → Ollama Self-RAG
- **Eval:** Celery `worker-eval` → DeepEval A/B → MLflow
- **Prod UI:** React 18 + Vite + nginx SSE proxy

### Completion checklist (Phases 0–5)

- [x] Dual-collection ingest (sovereign + naive baseline)
- [x] A/B eval with `hallucination_reduction_pct`
- [x] Sovereign HTTP guard + startup network probe
- [x] Rate limiting + API key auth
- [x] React + Vite prod frontend with SSE
- [x] `scripts/pull_models.sh`, `scripts/seed_eval_corpus.py`, `scripts/load_test.py`
- [x] Integration tests (`INTEGRATION_TEST=1 pytest tests/integration`)

## License

Private / portfolio project.
