FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir -e ".[ml]"

EXPOSE 8000

CMD ["uvicorn", "sovereign_rag.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
