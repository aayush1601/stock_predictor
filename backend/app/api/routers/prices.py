"""OHLCV price endpoint powering the dashboard candlestick chart."""
from __future__ import annotations

from fastapi import APIRouter, Query

from backend.app.api.deps import SettingsDep
from backend.app.schemas.api import PricesResponse
from services.data.prices import PriceService

router = APIRouter(tags=["prices"])


@router.get("/prices/{ticker}", response_model=PricesResponse, summary="OHLCV candles")
async def prices(
    ticker: str,
    settings: SettingsDep,
    days: int = Query(180, ge=20, le=750),
    market: str = "IN",
) -> PricesResponse:
    service = PriceService(
        yfinance_suffix=settings.yfinance_suffix, use_live=settings.data_use_live
    )
    data = service.get_candles(ticker.strip().upper(), market, days)
    return PricesResponse(**data)
