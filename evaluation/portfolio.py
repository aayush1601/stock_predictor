"""Return-based investment metrics (pure numpy).

Used by the backtester and any future performance reporting. All functions take a
sequence of *per-period simple returns* (e.g. 0.02 = +2%).
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np


def equity_curve(returns: Sequence[float], *, start: float = 1.0) -> list[float]:
    """Compound per-period returns into a wealth curve starting at ``start``."""
    curve = []
    value = start
    for r in returns:
        value *= 1.0 + r
        curve.append(value)
    return curve


def total_return(returns: Sequence[float]) -> float:
    """Cumulative return over all periods."""
    value = 1.0
    for r in returns:
        value *= 1.0 + r
    return value - 1.0


def cagr(returns: Sequence[float], *, periods_per_year: float = 12.0) -> float:
    """Annualized compound growth rate."""
    n = len(returns)
    if n == 0:
        return 0.0
    growth = 1.0 + total_return(returns)
    if growth <= 0:
        return -1.0
    years = n / periods_per_year
    return growth ** (1.0 / years) - 1.0 if years > 0 else 0.0


def max_drawdown(returns: Sequence[float]) -> float:
    """Largest peak-to-trough decline of the equity curve (negative number)."""
    curve = equity_curve(returns)
    if not curve:
        return 0.0
    peak = curve[0]
    mdd = 0.0
    for v in curve:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1.0)
    return mdd


def sharpe(
    returns: Sequence[float], *, risk_free: float = 0.0, periods_per_year: float = 12.0
) -> float:
    """Annualized Sharpe ratio. Returns 0 if volatility is zero."""
    if len(returns) < 2:
        return 0.0
    arr = np.asarray(returns, dtype=float) - risk_free / periods_per_year
    std = arr.std(ddof=1)
    if std == 0:
        return 0.0
    return float(arr.mean() / std * math.sqrt(periods_per_year))


def hit_rate(strategy: Sequence[float], benchmark: Sequence[float]) -> float:
    """Fraction of periods the strategy return beat the benchmark return."""
    pairs = list(zip(strategy, benchmark, strict=True))
    if not pairs:
        return 0.0
    return sum(1 for s, b in pairs if s > b) / len(pairs)
