"""FastAPI application factory + ASGI entrypoint.

Run with:  uvicorn backend.app.main:app --reload
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routers import analyze, health
from backend.app.core.config import Settings, get_settings
from backend.app.core.exceptions import (
    EquityResearchError,
    equity_research_exception_handler,
)
from backend.app.core.logging import configure_logging, get_logger
from backend.app.middleware.logging import RequestLoggingMiddleware
from backend.app.middleware.rate_limit import RateLimitMiddleware

logger = get_logger("app")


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

    @app.get("/", tags=["meta"], summary="Service banner")
    async def root() -> dict:
        return {
            "service": settings.project_name,
            "docs": "/docs",
            "health": "/health",
            "analyze": f"{settings.api_v1_prefix}/analyze",
        }

    return app


app = create_app()
