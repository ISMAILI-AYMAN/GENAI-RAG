#!/usr/bin/env bash
# Prefetch all models required for air-gapped deployment.
set -euo pipefail

echo "==> Pulling Ollama LLM"
ollama pull qwen2.5-coder:3b

echo "==> Prefetching HuggingFace embedding + reranker models"
python - <<'PY'
from sentence_transformers import SentenceTransformer, CrossEncoder
from fastembed import SparseTextEmbedding

print("Downloading BGE-large-en-v1.5...")
SentenceTransformer("BAAI/bge-large-en-v1.5")

print("Downloading BGE-reranker-base...")
CrossEncoder("BAAI/bge-reranker-base")

print("Downloading fastembed BM25...")
SparseTextEmbedding(model_name="Qdrant/bm25")

print("All models cached.")
PY

echo "==> Verify air-gap readiness"
python scripts/verify_airgap.py || true

echo "Done. Copy HF_HOME and FASTEMBED_CACHE_PATH into offline bundle per docs/airgap_runbook.md"
