#!/usr/bin/env sh
# Production entrypoint. Uses gunicorn with uvicorn workers and honours the $PORT
# provided by the host (Render/Railway/Fly). WEB_CONCURRENCY tunes worker count.
set -e

PORT="${PORT:-8000}"
WORKERS="${WEB_CONCURRENCY:-2}"

exec gunicorn backend.app.main:app \
  --worker-class uvicorn.workers.UvicornWorker \
  --workers "$WORKERS" \
  --bind "0.0.0.0:${PORT}" \
  --timeout 120 \
  --access-logfile - \
  --error-logfile -
