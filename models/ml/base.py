"""Predictor protocol — the contract all ML models honour."""
from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class Predictor(Protocol):
    """Maps an engineered feature dict to an outperformance probability."""

    name: str

    def predict_proba(self, features: dict[str, float]) -> float:
        """Return P(outperform benchmark) in [0, 1]."""

    def feature_importances(self, features: dict[str, float]) -> dict[str, float]:
        """Return per-feature contribution (SHAP-style) for explainability."""
