"""HeuristicEnsemble — a transparent logistic blend over agent scores.

This is the offline default predictor. It takes each agent's ``score`` (already in
[-1, 1]), applies analyst-style weights, and squashes the weighted sum through a
logistic to produce a calibrated-looking probability. Because the mapping is linear
before the sigmoid, per-agent contributions are exact — giving us honest
"SHAP-style" attributions without a trained model.
"""
from __future__ import annotations

import math

# Weights reflect how much each lens typically matters for a multi-week horizon.
DEFAULT_WEIGHTS: dict[str, float] = {
    "financial": 1.4,
    "valuation": 1.2,
    "technical": 1.0,
    "news": 0.9,
    "filings": 0.8,
    "sentiment": 0.6,
    "macro": 0.7,
    "risk": 1.0,
}


class HeuristicEnsemble:
    name = "heuristic_ensemble_v1"

    def __init__(self, weights: dict[str, float] | None = None, *, gain: float = 1.6) -> None:
        self._weights = weights or DEFAULT_WEIGHTS
        self._gain = gain  # controls how decisively probabilities move from 0.5

    def _weighted_terms(self, features: dict[str, float]) -> dict[str, float]:
        """Per-agent weighted contribution to the logit."""
        return {
            f"{agent}_score": features.get(f"{agent}_score", 0.0) * w
            for agent, w in self._weights.items()
        }

    def predict_proba(self, features: dict[str, float]) -> float:
        terms = self._weighted_terms(features)
        total_weight = sum(self._weights.values())
        logit = self._gain * sum(terms.values()) / total_weight
        return 1.0 / (1.0 + math.exp(-logit))

    def feature_importances(self, features: dict[str, float]) -> dict[str, float]:
        """Normalized absolute contribution of each agent to the decision."""
        terms = self._weighted_terms(features)
        magnitude = sum(abs(v) for v in terms.values()) or 1.0
        return {k: round(v / magnitude, 4) for k, v in terms.items()}
