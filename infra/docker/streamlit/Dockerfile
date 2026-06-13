FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY ui/streamlit ./ui/streamlit

RUN pip install --no-cache-dir -e ".[ui]"

EXPOSE 8501

CMD ["streamlit", "run", "ui/streamlit/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
