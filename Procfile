# Buildpack platforms (Heroku, Railway Nixpacks, Fly). Docker deploys use start.sh.
web: gunicorn backend.app.main:app --worker-class uvicorn.workers.UvicornWorker --workers ${WEB_CONCURRENCY:-2} --bind 0.0.0.0:${PORT:-8000} --timeout 120
