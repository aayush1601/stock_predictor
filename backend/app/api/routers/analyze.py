"""The headline endpoint: POST /analyze → full research report."""
from __future__ import annotations

import time

from fastapi import APIRouter

from backend.app.api.deps import CacheDep, OrchestratorDep
from backend.app.core.exceptions import InvalidHorizonError
from backend.app.schemas.api import AnalyzeRequest, AnalyzeResponse

router = APIRouter(tags=["analysis"])


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    summary="Run the full multi-agent equity analysis for a ticker",
)
async def analyze(
    payload: AnalyzeRequest,
    orchestrator: OrchestratorDep,
    cache: CacheDep,
) -> AnalyzeResponse:
    if payload.horizon_days not in (30, 60, 90):
        raise InvalidHorizonError("horizon_days must be 30, 60 or 90")

    cache_key = f"analyze:{payload.market}:{payload.ticker}:{payload.horizon_days}"
    cached = await cache.get(cache_key)
    started = time.perf_counter()

    if cached is not None:
        return AnalyzeResponse(report=cached, elapsed_ms=0.0)

    report = await orchestrator.analyze(
        ticker=payload.ticker,
        horizon_days=payload.horizon_days,
        market=payload.market,
    )
    elapsed_ms = (time.perf_counter() - started) * 1000
    await cache.set(cache_key, report.model_dump(mode="json"))
    return AnalyzeResponse(report=report, elapsed_ms=round(elapsed_ms, 1))


@router.get(
    "/analyze/{ticker}",
    response_model=AnalyzeResponse,
    summary="Convenience GET wrapper for /analyze",
)
async def analyze_get(
    ticker: str,
    orchestrator: OrchestratorDep,
    cache: CacheDep,
    horizon_days: int = 30,
    market: str = "IN",
) -> AnalyzeResponse:
    payload = AnalyzeRequest(ticker=ticker, horizon_days=horizon_days, market=market)
    return await analyze(payload, orchestrator, cache)
