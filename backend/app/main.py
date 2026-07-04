"""FastAPI application factory + ASGI entrypoint.

Run with:  uvicorn backend.app.main:app --reload
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.app.api.routers import analyze, health, prices
from backend.app.core.config import Settings, get_settings
from backend.app.core.exceptions import (
    EquityResearchError,
    equity_research_exception_handler,
)
from backend.app.core.logging import configure_logging, get_logger
from backend.app.middleware.logging import RequestLoggingMiddleware
from backend.app.middleware.rate_limit import RateLimitMiddleware

logger = get_logger("app")

# Repo root = backend/app/main.py → parents[2].
_FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "index.html"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings: Settings = app.state.settings
    logger.info("startup", env=settings.app_env.value, llm=settings.llm_provider.value)
    yield
    logger.info("shutdown")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, json_logs=settings.is_production)

    app = FastAPI(
        title=settings.project_name,
        version="0.2.0",
        description=(
            "Agentic AI equity-research platform for NSE/BSE. Returns an explainable "
            "probability that a stock outperforms the NIFTY 50 over 30/60/90 days."
        ),
        lifespan=lifespan,
    )
    app.state.settings = settings

    # Middleware (order: logging outermost, then rate limit).
    app.add_middleware(
        RateLimitMiddleware,
        per_minute=settings.rate_limit_per_minute,
        enabled=settings.rate_limit_enabled,
    )
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Exception handlers
    app.add_exception_handler(EquityResearchError, equity_research_exception_handler)

    # Routers
    app.include_router(health.router)
    app.include_router(analyze.router, prefix=settings.api_v1_prefix)
    app.include_router(prices.router, prefix=settings.api_v1_prefix)

    @app.get("/", tags=["meta"], include_in_schema=False)
    async def root() -> FileResponse:
        return FileResponse(_FRONTEND, media_type="text/html")

    @app.get("/dashboard", tags=["meta"], include_in_schema=False)
    async def dashboard() -> FileResponse:
        return FileResponse(_FRONTEND, media_type="text/html")

    @app.get("/frontend/{file_path:path}", tags=["meta"], include_in_schema=False)
    async def serve_static(file_path: str):
        # Prevent directory traversal attacks
        clean_path = os.path.normpath(file_path).lstrip("/")
        if clean_path.startswith("..") or os.path.isabs(clean_path):
            raise HTTPException(status_code=403, detail="Access denied")
        
        repo_root = Path(__file__).resolve().parents[2]
        full_path = repo_root / "frontend" / clean_path
        
        if not full_path.exists() or full_path.is_dir():
            raise HTTPException(status_code=404, detail="File not found")
            
        # Determine content-type
        content_type = "text/plain"
        if file_path.endswith(".css"):
            content_type = "text/css"
        elif file_path.endswith(".js"):
            content_type = "text/javascript"
        elif file_path.endswith(".png"):
            content_type = "image/png"
        elif file_path.endswith(".jpg") or file_path.endswith(".jpeg"):
            content_type = "image/jpeg"
        elif file_path.endswith(".svg"):
            content_type = "image/svg+xml"
        elif file_path.endswith(".json"):
            content_type = "application/json"
            
        with open(full_path, "rb") as f:
            return Response(content=f.read(), media_type=content_type)

    return app


app = create_app()
