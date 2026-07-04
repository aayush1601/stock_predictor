"""The final research-report schema — the platform's headline deliverable.

Fuses all agent results into an explainable, professional-looking object that the
API returns and the dashboard / PDF renderer consumes.
"""
from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from .common import AgentResult, Rating, RiskLevel, Signal


class Prediction(BaseModel):
    """The core quantitative call."""

    horizon_days: int
    outperform_probability: float = Field(
        ..., ge=0.0, le=1.0, description="P(stock beats NIFTY 50 over the horizon)"
    )
    rating: Rating
    confidence: float = Field(..., ge=0.0, le=1.0)
    model_name: str = Field("ensemble", description="Model that produced the probability")


class Explanation(BaseModel):
    """Why the prediction was made — never optional."""

    top_reasons: list[str]
    positive_signals: list[Signal] = Field(default_factory=list)
    negative_signals: list[Signal] = Field(default_factory=list)
    feature_importances: dict[str, float] = Field(
        default_factory=dict, description="SHAP-style contribution per feature"
    )
    recommended_horizon_days: int | None = None


class ResearchReport(BaseModel):
    """Full analyst report returned by POST /analyze."""

    ticker: str
    company_name: str | None = None
    market: str = "IN"
    benchmark: str = "^NSEI"
    as_of: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    prediction: Prediction
    explanation: Explanation
    risk_level: RiskLevel
    composite_score: float = Field(..., ge=-1.0, le=1.0)

    agent_results: list[AgentResult] = Field(default_factory=list)
    disclaimer: str = (
        "Educational project. Not investment advice. No warranty. Do your own research."
    )
