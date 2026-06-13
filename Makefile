.PHONY: up down build logs health ready ping init-collections

up:
	docker compose --profile dev up -d --build

down:
	docker compose --profile dev down

build:
	docker compose build

logs:
	docker compose logs -f api worker-ingest worker-eval

health:
	curl -s http://localhost:8000/health | python -m json.tool

ready:
	curl -s http://localhost:8000/ready | python -m json.tool

ping:
	docker compose exec worker-ingest celery -A sovereign_rag.workers.celery_app:celery_app call sovereign_rag.workers.tasks.ping.ping

benchmark:
	python scripts/benchmark_retrieval.py

init-collections:
	docker compose exec api python -m sovereign_rag.storage.collections

prod:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml --profile prod up -d --build
