"""Backtesting engine (Phase 11).

Replays a :class:`Predictor` across a multi-period, multi-ticker panel and evaluates
it both as a *classifier* (did it call outperformance correctly?) and as a *strategy*
(what would going long its picks have earned vs Buy & Hold and the NIFTY 50?).

Offline, the panel is synthetic but coherent: forward excess returns are driven by a
latent function of the agent scores plus noise, and the market path includes a
drawdown regime — so Sharpe, max-drawdown and hit-rate are meaningful. When real
history is available, replace :func:`generate_panel` with a loader over dated agent
outputs + realized forward returns; the ``Backtester`` is unchanged.

Run:  ``python -m evaluation.backtest``
"""
from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from evaluation.metrics import classification_metrics
from evaluation.portfolio import cagr, hit_rate, max_drawdown, sharpe, total_return
from models.ml import load_predictor
from models.ml.base import Predictor
from models.ml.features import AGENT_FEATURES

# Generative influence of each agent score on realized excess return. Mirrors the
# training relationship but is an *independent world* — the backtest tests
# generalization, not memorization.
_GEN_WEIGHTS = np.array([1.4, 1.2, 1.0, 0.8, 0.7, 0.5, 0.6, 1.1])
_GEN_WEIGHTS = _GEN_WEIGHTS / np.linalg.norm(_GEN_WEIGHTS)


@dataclass(slots=True)
class BacktestSample:
    period: int
    ticker: str
    features: dict[str, float]
    stock_return: float
    benchmark_return: float

    @property
    def outperformed(self) -> int:
        return int(self.stock_return > self.benchmark_return)


@dataclass(slots=True)
class BacktestResult:
    periods: int
    n_predictions: int
    threshold: float
    classification: dict = field(default_factory=dict)
    strategy: dict = field(default_factory=dict)
    benchmark: dict = field(default_factory=dict)
    buy_and_hold: dict = field(default_factory=dict)
    equity_curves: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def generate_panel(
    *, n_periods: int = 96, n_tickers: int = 30, seed: int = 11,
    excess_scale: float = 0.06, resid: float = 0.05, gain: float = 1.3,
) -> list[BacktestSample]:
    """Create a synthetic dated panel of (features → realized returns)."""
    rng = np.random.default_rng(seed)
    risk_idx = AGENT_FEATURES.index("risk_score")
    samples: list[BacktestSample] = []

    for p in range(n_periods):
        # Market path with a mid-sample drawdown regime to stress the metrics.
        drift = 0.008
        if 40 <= p < 55:            # ~15-period bear phase
            drift = -0.02
        bench_ret = float(rng.normal(drift, 0.045))

        for t in range(n_tickers):
            scores = rng.normal(0.0, 0.5, size=len(AGENT_FEATURES))
            scores[risk_idx] -= 0.2
            scores = np.clip(scores, -1.0, 1.0)
            latent = float(scores @ _GEN_WEIGHTS)
            excess = excess_scale * np.tanh(gain * latent) + rng.normal(0.0, resid)
            samples.append(
                BacktestSample(
                    period=p,
                    ticker=f"T{t:02d}",
                    features=dict(zip(AGENT_FEATURES, scores.tolist(), strict=True)),
                    stock_return=bench_ret + float(excess),
                    benchmark_return=bench_ret,
                )
            )
    return samples


class Backtester:
    """Replays a predictor over a panel as a long-only, equal-weight strategy."""

    def __init__(self, *, threshold: float = 0.55, periods_per_year: float = 12.0) -> None:
        self._threshold = threshold
        self._ppy = periods_per_year

    def run(self, predictor: Predictor, samples: list[BacktestSample]) -> BacktestResult:
        by_period: dict[int, list[BacktestSample]] = defaultdict(list)
        for s in samples:
            by_period[s.period].append(s)

        strat_returns: list[float] = []
        bench_returns: list[float] = []
        bh_returns: list[float] = []
        probas: list[float] = []
        labels: list[int] = []

        for period in sorted(by_period):
            rows = by_period[period]
            bench = rows[0].benchmark_return
            picks = []
            for s in rows:
                pr = predictor.predict_proba(s.features)
                probas.append(pr)
                labels.append(s.outperformed)
                if pr >= self._threshold:
                    picks.append(s.stock_return)
            # Long the picks equally; if none qualify, stay in the index.
            strat_returns.append(float(np.mean(picks)) if picks else bench)
            bench_returns.append(bench)
            bh_returns.append(float(np.mean([s.stock_return for s in rows])))

        return BacktestResult(
            periods=len(by_period),
            n_predictions=len(probas),
            threshold=self._threshold,
            classification=classification_metrics(labels, probas),
            strategy=self._perf(strat_returns),
            benchmark=self._perf(bench_returns),
            buy_and_hold=self._perf(bh_returns),
            equity_curves={
                "strategy_vs_benchmark_hit_rate": round(hit_rate(strat_returns, bench_returns), 4),
            },
        )

    def _perf(self, returns: list[float]) -> dict:
        return {
            "total_return": round(total_return(returns), 4),
            "cagr": round(cagr(returns, periods_per_year=self._ppy), 4),
            "max_drawdown": round(max_drawdown(returns), 4),
            "sharpe": round(sharpe(returns, periods_per_year=self._ppy), 4),
        }


def temporal_split(
    samples: list[BacktestSample], *, train_frac: float = 0.7
) -> tuple[list[BacktestSample], list[BacktestSample]]:
    """Split by period so test periods come strictly after train periods."""
    periods = sorted({s.period for s in samples})
    cutoff = periods[int(len(periods) * train_frac)]
    train = [s for s in samples if s.period < cutoff]
    test = [s for s in samples if s.period >= cutoff]
    return train, test


def _print_report(result: BacktestResult) -> None:
    print(f"\nBacktest — {result.periods} periods, {result.n_predictions} predictions, "
          f"threshold {result.threshold}")
    c = result.classification
    print(f"\nClassification:  acc={c['accuracy']}  precision={c['precision']}  "
          f"recall={c['recall']}  f1={c['f1']}  roc_auc={c['roc_auc']}")
    print(f"Confusion:       TP={c['tp']} FP={c['fp']} TN={c['tn']} FN={c['fn']}")
    cols = ["total_return", "cagr", "max_drawdown", "sharpe"]
    print(f"\n{'':<14}" + " ".join(f"{c:>14}" for c in cols))
    for name, key in [("Strategy", "strategy"), ("NIFTY 50", "benchmark"),
                      ("Buy & Hold", "buy_and_hold")]:
        m = getattr(result, key)
        print(f"{name:<14}" + " ".join(f"{m[c]:>14.4f}" for c in cols))
    print(f"\nStrategy beat benchmark in "
          f"{result.equity_curves['strategy_vs_benchmark_hit_rate']:.0%} of periods.")


if __name__ == "__main__":
    panel = generate_panel()
    _train, test = temporal_split(panel, train_frac=0.7)
    predictor = load_predictor()  # deployed model, or heuristic fallback
    result = Backtester(threshold=0.55).run(predictor, test)
    _print_report(result)
    out = Path("models/artifacts/backtest.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result.to_dict(), indent=2))
    print(f"\nSaved: {out}")
