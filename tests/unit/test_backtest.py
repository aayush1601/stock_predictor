"""Tests for the Phase 11 backtesting engine."""
import pytest

from evaluation import portfolio as pf
from evaluation.backtest import (
    Backtester,
    generate_panel,
    temporal_split,
)
from models.ml import HeuristicEnsemble


# ── Portfolio metrics ────────────────────────────────────────────────────
def test_total_return_and_equity_curve():
    r = [0.1, -0.1, 0.05]
    curve = pf.equity_curve(r)
    assert curve[-1] == pytest.approx(1.1 * 0.9 * 1.05)
    assert pf.total_return(r) == pytest.approx(curve[-1] - 1.0)


def test_max_drawdown_detects_trough():
    # Up then a 20% drop from the peak.
    r = [0.25, -0.20, 0.0]
    assert pf.max_drawdown(r) == pytest.approx(-0.20, abs=1e-9)


def test_max_drawdown_monotonic_up_is_zero():
    assert pf.max_drawdown([0.01, 0.02, 0.03]) == 0.0


def test_sharpe_zero_vol_is_zero():
    assert pf.sharpe([0.01, 0.01, 0.01]) == 0.0


def test_sharpe_positive_for_good_series():
    assert pf.sharpe([0.02, 0.03, 0.01, 0.025], periods_per_year=12) > 0


def test_hit_rate():
    assert pf.hit_rate([0.02, 0.01, -0.01], [0.01, 0.02, -0.02]) == pytest.approx(2 / 3)


# ── Panel + backtester ───────────────────────────────────────────────────
def test_panel_shape_and_determinism():
    a = generate_panel(n_periods=10, n_tickers=5, seed=1)
    b = generate_panel(n_periods=10, n_tickers=5, seed=1)
    assert len(a) == 50
    assert a[0].stock_return == b[0].stock_return  # deterministic
    assert set(a[0].features) == {
        "financial_score", "valuation_score", "technical_score", "news_score",
        "filings_score", "sentiment_score", "macro_score", "risk_score",
    }


def test_temporal_split_is_ordered():
    panel = generate_panel(n_periods=20, n_tickers=3, seed=2)
    train, test = temporal_split(panel, train_frac=0.7)
    assert max(s.period for s in train) < min(s.period for s in test)


def test_backtester_runs_and_reports_all_benchmarks():
    panel = generate_panel(n_periods=40, n_tickers=20, seed=5)
    result = Backtester(threshold=0.55).run(HeuristicEnsemble(), panel)
    assert result.periods == 40
    assert result.n_predictions == 40 * 20
    for block in (result.strategy, result.benchmark, result.buy_and_hold):
        assert {"total_return", "cagr", "max_drawdown", "sharpe"} <= set(block)
    assert 0.0 <= result.classification["roc_auc"] <= 1.0
    # Max drawdown is non-positive by definition.
    assert result.strategy["max_drawdown"] <= 0.0


def test_backtester_strategy_has_edge_over_benchmark():
    # With a learnable signal, longing high-proba names should beat the index on
    # a risk-adjusted basis over a reasonably long panel.
    panel = generate_panel(n_periods=96, n_tickers=30, seed=7)
    result = Backtester(threshold=0.55).run(HeuristicEnsemble(), panel)
    assert result.strategy["sharpe"] >= result.benchmark["sharpe"]
