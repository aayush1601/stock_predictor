# syntax=docker/dockerfile:1
# Production image for the Agentic AI Equity Research Platform.
# Offline-first: the core image needs no ML/data libraries — it ships the trained
# model artifact and serves predictions with numpy only. Add requirements-ml.txt in
# a derived image to enable live data / FinBERT / ChromaDB.
FROM python:3.11-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    APP_ENV=production \
    PORT=8000

WORKDIR /app

# Install core deps first for better layer caching.
COPY requirements.txt ./
RUN pip install -r requirements.txt

# Copy source: top-level packages + backend + frontend + trained artifact.
COPY pyproject.toml README.md ./
COPY backend ./backend
COPY agents ./agents
COPY services ./services
COPY models ./models
COPY pipelines ./pipelines
COPY rag ./rag
COPY evaluation ./evaluation
COPY database ./database
COPY frontend ./frontend
COPY deployment/docker/start.sh ./start.sh

# Run as a non-root user.
RUN chmod +x ./start.sh \
    && adduser --disabled-password --gecos "" appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health').status==200 else 1)"

# gunicorn manages uvicorn workers; honours $PORT (Render/Railway inject it).
CMD ["./start.sh"]
