# Deployment guide

The platform is **offline-first**: the production image ships the trained model
artifact and serves predictions with numpy only — no ML/data libraries required. Live
data, FinBERT, and ChromaDB are opt-in upgrades.

## 1. Local — Docker Compose (API + Redis + Postgres)

```bash
docker compose -f deployment/docker/docker-compose.yml up --build
# API      → http://localhost:8000
# Dashboard → http://localhost:8000/dashboard
# Docs     → http://localhost:8000/docs
```

Redis and Postgres are optional; the API runs standalone (in-memory cache) if you
only start the `api` service.

## 2. Local — single container

```bash
docker build -f deployment/docker/Dockerfile -t equity-research .
docker run -p 8000:8000 -e APP_ENV=production equity-research
```

The container runs `gunicorn` with uvicorn workers as a non-root user, exposes a
`/health` check, and honours `$PORT` and `$WEB_CONCURRENCY`.

## 3. Render (one-click blueprint)

1. Push the repo to GitHub.
2. In Render → **New → Blueprint**, point it at the repo. It reads
   [`render.yaml`](../render.yaml) and provisions a Docker web service.
3. Health check is `/health`; the dashboard is at `/dashboard`.

## 4. Railway

Railway auto-detects [`railway.json`](../railway.json) (Dockerfile build,
`/health` check). Or use the `Procfile` with the Nixpacks builder.

## Environment variables

| Var | Default | Purpose |
|---|---|---|
| `APP_ENV` | `production` | `development` enables console logs; `production` → JSON |
| `LOG_LEVEL` | `INFO` | Log verbosity |
| `DATA_USE_LIVE` | `true` | Try live yfinance before synthetic fallback |
| `LLM_PROVIDER` | `offline` | `offline` / `openai` / `anthropic` / `gemini` |
| `CACHE_BACKEND` | `memory` | `memory` or `redis` (set `REDIS_URL`) |
| `RATE_LIMIT_PER_MINUTE` | `60` | Per-IP request budget |
| `WEB_CONCURRENCY` | `2` | gunicorn worker count |
| `MODEL_ARTIFACT_PATH` | `models/artifacts/model.json` | Trained model; delete to use heuristic |

Copy [`.env.example`](../.env.example) to `.env` for local overrides.

## Enabling the heavier features in production

Build a derived image that also installs the extras, e.g.:

```dockerfile
FROM equity-research
USER root
RUN pip install -r requirements-ml.txt      # yfinance, FinBERT, chromadb, xgboost…
USER appuser
```

Then set `DATA_USE_LIVE=true` (live NSE data), install `transformers` (FinBERT
sentiment auto-activates), and `sentence-transformers`+`chromadb` (semantic RAG).
No application code changes — every upgrade sits behind an existing interface.

## Retraining before deploy

```bash
python -m training.train          # regenerates models/artifacts/model.json
```

The artifact is committed and baked into the image, so deployments are reproducible.

## CI

[`.github/workflows/ci.yml`](../.github/workflows/ci.yml) runs ruff + pytest (with
scikit-learn) on every push/PR. Wire your platform's auto-deploy to `main` for
continuous delivery.
