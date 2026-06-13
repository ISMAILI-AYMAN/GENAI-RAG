# Air-Gap Deployment Runbook

## 1. Prefetch models (connected machine)

```bash
ollama pull qwen2.5-coder:3b
# HuggingFace models download on first ingest/query (BGE, BM25, reranker)
```

## 2. Export artifacts

```bash
tar -czf hf-cache.tar.gz -C $HF_HOME .
tar -czf ollama-blobs.tar.gz -C ~/.ollama .
```

## 3. Import on air-gapped target

```bash
mkdir -p /models/huggingface
tar -xzf hf-cache.tar.gz -C /models/huggingface
tar -xzf ollama-blobs.tar.gz -C ~/.ollama
```

## 4. Configure

```env
SOVEREIGN_MODE=true
HF_HUB_OFFLINE=1
TRANSFORMERS_OFFLINE=1
```

## 5. Verify

```bash
python scripts/verify_airgap.py
docker compose --profile prod up -d
curl http://localhost/api/health -H "X-API-Key: dev-local-key"
```
