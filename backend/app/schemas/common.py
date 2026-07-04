"""Shared enums and value objects used across agents, the orchestrator and the API.

These are the *contract*: every specialist agent returns an :class:`AgentResult`,
so the orchestrator, prediction and explainability layers can treat all agents
uniformly. Scores are normalized to ``[-1, 1]`` (bearish → bullish) and confidence
to ``[0, 1]``.
"""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class Horizon(int, Enum):
    """Supported investment horizons in trading-calendar days."""

    M1 = 30
    M2 = 60
    M3 = 90


class Rating(str, Enum):
    strong_buy = "STRONG_BUY"
    buy = "BUY"
    hold = "HOLD"
    sell = "SELL"
    strong_sell = "STRONG_SELL"


class RiskLevel(str, Enum):
    low = "LOW"
    medium = "MEDIUM"
    high = "HIGH"


class SignalDirection(str, Enum):
    bullish = "BULLISH"
    bearish = "BEARISH"
    neutral = "NEUTRAL"


class Signal(BaseModel):
    """A single human-readable driver produced by an agent."""

    model_config = ConfigDict(frozen=True)

    label: str = Field(..., description="Short name, e.g. 'ROE'")
    direction: SignalDirection
    detail: str = Field(..., description="One-line explanation of why this matters")
    weight: float = Field(1.0, ge=0, description="Relative importance within the agent")


class Evidence(BaseModel):
    """Traceable source backing a signal (for citations / explainability)."""

    source: str
    snippet: str | None = None
    url: str | None = None


class AgentResult(BaseModel):
    """Uniform output contract for every specialist agent."""

    agent: str = Field(..., description="Agent identifier, e.g. 'valuation'")
    score: float = Field(..., ge=-1.0, le=1.0, description="Bearish(-1) → Bullish(+1)")
    confidence: float = Field(..., ge=0.0, le=1.0)
    summary: str = Field(..., description="Analyst-style one-paragraph verdict")
    signals: list[Signal] = Field(default_factory=list)
    metrics: dict[str, float] = Field(
        default_factory=dict, description="Raw numeric features for the ML layer"
    )
    evidence: list[Evidence] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def direction(self) -> SignalDirection:
        if self.score > 0.15:
            return SignalDirection.bullish
        if self.score < -0.15:
            return SignalDirection.bearish
        return SignalDirection.neutral
