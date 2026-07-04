"""Health / readiness endpoints."""
from __future__ import annotations

from fastapi import APIRouter

from backend.app.api.deps import SettingsDep
from backend.app.schemas.api import HealthResponse

router = APIRouter(tags=["health"])

_VERSION = "0.2.0"


@router.get("/health", response_model=HealthResponse, summary="Liveness/readiness probe")
async def health(settings: SettingsDep) -> HealthResponse:
    return HealthResponse(
        status="ok",
        version=_VERSION,
        environment=settings.app_env.value,
        llm_provider=settings.llm_provider.value,
    )
