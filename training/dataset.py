"""Synthetic training dataset (Phase 7).

Generates labelled samples of the form *(agent feature vector → did the stock
outperform NIFTY over the horizon?)*. Because live history is unavailable offline,
we simulate a **learnable latent relationship**: a ground-truth weighting of the
agent scores drives the outperformance probability, with noise so the task is
non-trivial. Models must recover that structure — which lets the comparison harness
produce meaningful, differentiated metrics.

When real backtestable data is wired in (Phase 11), swap ``build_dataset`` for a
loader over historical agent outputs + realized forward returns; the training and
inference code downstream is unchanged.
"""
from __future__ import annotations

import numpy as np

from models.ml.features import AGENT_FEATURES

# Ground-truth influence of each agent score on true outperformance. Mirrors the
# analyst weighting used by the heuristic, with risk correctly negative.
_TRUE_WEIGHTS: dict[str, float] = {
    "financial_score": 1.4,
    "valuation_score": 1.2,
    "technical_score": 1.0,
    "news_score": 0.8,
    "filings_score": 0.7,
    "sentiment_score": 0.5,
    "macro_score": 0.6,
    "risk_score": 1.1,
}


def build_dataset(
    n_samples: int = 4000, *, seed: int = 42, noise: float = 0.6, gain: float = 1.3
) -> tuple[list[dict[str, float]], list[int]]:
    """Return ``(X, y)`` where X is a list of feature dicts and y are 0/1 labels."""
    rng = np.random.default_rng(seed)
    w = np.array([_TRUE_WEIGHTS[f] for f in AGENT_FEATURES])
    w = w / np.linalg.norm(w)

    # Correlated-ish scores in [-1, 1]; risk skews negative like the real agent.
    scores = rng.normal(0.0, 0.5, size=(n_samples, len(AGENT_FEATURES)))
    risk_idx = AGENT_FEATURES.index("risk_score")
    scores[:, risk_idx] -= 0.2
    scores = np.clip(scores, -1.0, 1.0)

    logits = gain * (scores @ w) + rng.normal(0.0, noise, size=n_samples)
    probs = 1.0 / (1.0 + np.exp(-logits))
    labels = (rng.uniform(size=n_samples) < probs).astype(int)

    X = [dict(zip(AGENT_FEATURES, row, strict=True)) for row in scores]
    return X, labels.tolist()


def to_matrix(X: list[dict[str, float]]) -> np.ndarray:
    """Stack feature dicts into an (n, d) matrix in canonical feature order."""
    return np.array([[row[f] for f in AGENT_FEATURES] for row in X], dtype=np.float64)
