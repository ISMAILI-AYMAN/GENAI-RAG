FROM python:3.11-slim

ARG INSTALL_EXTRAS=ml,eval

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir -e ".[${INSTALL_EXTRAS}]"

CMD ["celery", "-A", "sovereign_rag.workers.celery_app:celery_app", "worker", "--loglevel=info"]
