"""Deterministic helpers to turn raw metrics into normalized [-1, 1] scores.

Kept dependency-free (pure Python) so agents work in the offline core. When real
data + trained models arrive (Phase 7), these heuristics become the *fallback* and
feature-engineering layer rather than the primary predictor.
"""
from __future__ import annotations

from collections.abc import Iterable


def clamp(x: float, low: float = -1.0, high: float = 1.0) -> float:
    return max(low, min(high, x))


def band_score(value: float, low: float, high: float) -> float:
    """Map ``value`` from [low, high] linearly to [-1, 1] (clamped).

    ``low`` → -1 (bad/bearish), ``high`` → +1 (good/bullish).
    """
    if high == low:
        return 0.0
    return clamp((value - low) / (high - low) * 2 - 1)


def higher_better(value: float, low: float, high: float) -> float:
    """Alias for :func:`band_score` — larger is more bullish."""
    return band_score(value, low, high)


def lower_better(value: float, low: float, high: float) -> float:
    """Inverse of :func:`band_score` — smaller is more bullish (e.g. debt, PE)."""
    return -band_score(value, low, high)


def mean(values: Iterable[float]) -> float:
    vals = list(values)
    return sum(vals) / len(vals) if vals else 0.0
