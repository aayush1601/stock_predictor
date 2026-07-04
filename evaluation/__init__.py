"""Backtesting & evaluation (Phase 11).

Import submodules directly (``from evaluation.backtest import Backtester``) — kept out
of this package init so ``python -m evaluation.backtest`` runs without a re-import
warning.
"""
from evaluation.metrics import classification_metrics

__all__ = ["classification_metrics"]
