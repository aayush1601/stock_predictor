"""Request / response models for the REST API."""
from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from .report import ResearchReport


class AnalyzeRequest(BaseModel):
    """Body for POST /analyze."""

    ticker: str = Field(..., min_length=1, max_length=20, examples=["TCS", "RELIANCE"])
    horizon_days: int = Field(30, description="Investment horizon: 30, 60 or 90")
    market: str = Field("IN", description="IN (NSE/BSE) or US")

    @field_validator("ticker")
    @classmethod
    def _normalize_ticker(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("horizon_days")
    @classmethod
    def _valid_horizon(cls, v: int) -> int:
        if v not in (30, 60, 90):
            raise ValueError("horizon_days must be one of 30, 60, 90")
        return v


class AnalyzeResponse(BaseModel):
    """Envelope returned by POST /analyze."""

    report: ResearchReport
    elapsed_ms: float


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str
    environment: str
    llm_provider: str


class Candle(BaseModel):
    time: str  # YYYY-MM-DD
    open: float
    high: float
    low: float
    close: float
    volume: int


class PricesResponse(BaseModel):
    ticker: str
    currency: str
    is_synthetic: bool
    candles: list[Candle]
