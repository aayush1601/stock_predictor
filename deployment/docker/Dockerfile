# syntax=docker/dockerfile:1
# Backend image for the Agentic AI Equity Research Platform.
FROM python:3.11-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install core deps first for better layer caching.
COPY requirements.txt ./
RUN pip install -r requirements.txt

# Copy the source (top-level packages + backend).
COPY pyproject.toml README.md ./
COPY backend ./backend
COPY agents ./agents
COPY services ./services
COPY models ./models
COPY pipelines ./pipelines
COPY rag ./rag
COPY evaluation ./evaluation
COPY database ./database

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health').status==200 else 1)"

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
