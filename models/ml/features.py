"""Canonical feature spec shared by training and inference.

Keeping one ordered list guarantees train/infer parity: the model is trained on
exactly the features the Prediction Agent produces at request time. We use the eight
agent scores as the model's input space — compact, interpretable and always present.
"""
from __future__ import annotations

AGENT_FEATURES: list[str] = [
    "financial_score",
    "valuation_score",
    "technical_score",
    "news_score",
    "filings_score",
    "sentiment_score",
    "macro_score",
    "risk_score",
]


def extract_vector(features: dict[str, float]) -> list[float]:
    """Pull the canonical feature vector (defaulting missing keys to 0)."""
    return [float(features.get(name, 0.0)) for name in AGENT_FEATURES]
