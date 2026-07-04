"""Financial sentiment scoring.

Default: a fast, dependency-free finance lexicon returning a score in [-1, 1].
Upgrade path: when ``transformers`` is available, load ProsusAI/finbert once and use
it instead — the public :func:`score_sentiment` signature stays identical, so agents
never change.
"""
from __future__ import annotations

import re
from functools import lru_cache

_POSITIVE = {
    "beat", "beats", "growth", "surge", "record", "profit", "profitable", "upgrade",
    "outperform", "strong", "expansion", "gain", "gains", "rally", "bullish", "rise",
    "higher", "raised", "wins", "order", "orders", "partnership", "approval", "boost",
    "robust", "improve", "improved", "momentum", "demand", "dividend", "buyback",
    "confident", "resilient", "accelerate", "accelerated", "healthy", "expand",
    "expanding", "reaffirm", "outperformance", "upbeat", "solid",
}
_NEGATIVE = {
    "miss", "misses", "decline", "fall", "falls", "loss", "losses", "downgrade",
    "underperform", "weak", "cut", "cuts", "lawsuit", "probe", "fraud", "default",
    "bearish", "drop", "plunge", "slump", "warning", "risk", "risks", "recall",
    "layoff", "layoffs", "debt", "concern", "concerns", "slowdown", "delay", "fine",
    "cautious", "soft", "uneven", "pressure", "sluggish", "subdued", "moderated",
    "headwind", "headwinds", "delayed", "muted", "volatility",
}

_WORD_RE = re.compile(r"[a-zA-Z']+")


@lru_cache(maxsize=1)
def _try_finbert():
    """Lazily construct a FinBERT pipeline if transformers is installed; else None."""
    try:
        from transformers import pipeline  # type: ignore
    except Exception:
        return None
    try:
        return pipeline("sentiment-analysis", model="ProsusAI/finbert")
    except Exception:
        return None


def score_sentiment(text: str) -> float:
    """Return a sentiment score in [-1, 1] (negative → positive)."""
    if not text or not text.strip():
        return 0.0

    finbert = _try_finbert()
    if finbert is not None:
        try:
            out = finbert(text[:512])[0]
            label = out["label"].lower()
            score = float(out["score"])
            if label == "positive":
                return score
            if label == "negative":
                return -score
            return 0.0
        except Exception:
            pass  # fall through to lexicon

    words = _WORD_RE.findall(text.lower())
    pos = sum(1 for w in words if w in _POSITIVE)
    neg = sum(1 for w in words if w in _NEGATIVE)
    total = pos + neg
    if total == 0:
        return 0.0
    return (pos - neg) / total
