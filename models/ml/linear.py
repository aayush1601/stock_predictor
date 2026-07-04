"""LinearModelPredictor — the deployable, dependency-free predictor.

A logistic model is trained with scikit-learn (Phase 7), then its standardizer +
coefficients are exported to a small JSON artifact. Inference here uses **only
numpy**, so the production path keeps the offline-first guarantee: no sklearn needed
to serve predictions. It implements the same :class:`Predictor` protocol as
:class:`HeuristicEnsemble`, so it drops in behind the agent seam unchanged.

Feature importances are the standardized per-feature contributions to the logit —
exact for a linear model, i.e. honest SHAP values without an explainer.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from .features import AGENT_FEATURES


class LinearModelPredictor:
    def __init__(
        self,
        *,
        weights: dict[str, float],
        intercept: float,
        mean: dict[str, float],
        std: dict[str, float],
        name: str = "logistic_v1",
        metadata: dict | None = None,
    ) -> None:
        self.name = name
        self._w = weights
        self._b = intercept
        self._mean = mean
        self._std = std
        self.metadata = metadata or {}

    def _standardized(self, features: dict[str, float]) -> dict[str, float]:
        out: dict[str, float] = {}
        for f in AGENT_FEATURES:
            std = self._std.get(f, 1.0) or 1.0
            out[f] = (float(features.get(f, 0.0)) - self._mean.get(f, 0.0)) / std
        return out

    def _logit(self, features: dict[str, float]) -> float:
        x = self._standardized(features)
        return self._b + sum(self._w.get(f, 0.0) * x[f] for f in AGENT_FEATURES)

    def predict_proba(self, features: dict[str, float]) -> float:
        z = self._logit(features)
        z = max(-30.0, min(30.0, z))  # guard overflow
        return 1.0 / (1.0 + math.exp(-z))

    def feature_importances(self, features: dict[str, float]) -> dict[str, float]:
        x = self._standardized(features)
        contrib = {f: self._w.get(f, 0.0) * x[f] for f in AGENT_FEATURES}
        magnitude = sum(abs(v) for v in contrib.values()) or 1.0
        return {f: round(v / magnitude, 4) for f, v in contrib.items()}

    # ── (de)serialization ────────────────────────────────────────────────
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "weights": self._w,
            "intercept": self._b,
            "mean": self._mean,
            "std": self._std,
            "features": AGENT_FEATURES,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, d: dict) -> LinearModelPredictor:
        return cls(
            weights=d["weights"],
            intercept=d["intercept"],
            mean=d["mean"],
            std=d["std"],
            name=d.get("name", "logistic_v1"),
            metadata=d.get("metadata", {}),
        )

    def save(self, path: str | Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(self.to_dict(), indent=2))

    @classmethod
    def load(cls, path: str | Path) -> LinearModelPredictor:
        return cls.from_dict(json.loads(Path(path).read_text()))
