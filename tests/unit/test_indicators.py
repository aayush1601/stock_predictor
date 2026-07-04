"""Unit tests for the in-repo technical indicators (no network)."""
import numpy as np
import pandas as pd
import pytest

from services.data import indicators as ind


def _ohlcv(closes: list[float]) -> pd.DataFrame:
    idx = pd.date_range("2023-01-01", periods=len(closes), freq="D")
    close = pd.Series(closes, index=idx, dtype=float)
    return pd.DataFrame(
        {
            "Open": close.shift(1).fillna(close),
            "High": close * 1.01,
            "Low": close * 0.99,
            "Close": close,
            "Volume": pd.Series(np.full(len(closes), 1000.0), index=idx),
        }
    )


def test_sma_matches_manual():
    s = pd.Series([1, 2, 3, 4, 5], dtype=float)
    assert ind.sma(s, 2).iloc[-1] == pytest.approx(4.5)


def test_rsi_bounds_and_regime():
    rising = _ohlcv([float(i) for i in range(1, 60)])
    falling = _ohlcv([float(i) for i in range(60, 1, -1)])
    r_up = ind.rsi(rising["Close"]).iloc[-1]
    r_down = ind.rsi(falling["Close"]).iloc[-1]
    assert 0 <= r_up <= 100 and 0 <= r_down <= 100
    assert r_up > 70          # persistent gains → overbought
    assert r_down < 30        # persistent losses → oversold


def test_adx_non_negative():
    df = _ohlcv([float(i) for i in range(1, 80)])
    a = ind.adx(df).iloc[-1]
    assert a >= 0


def test_macd_histogram_present():
    df = _ohlcv([float(i) for i in range(1, 80)])
    m = ind.macd(df["Close"])
    assert {"macd", "signal", "hist"} <= set(m.columns)


def test_compute_features_keys_and_price():
    closes = [100 + i for i in range(260)]  # steady uptrend, >252 for 52w
    df = _ohlcv(closes)
    feats = ind.compute_technical_features(df)
    for key in ("price", "sma_50", "sma_200", "rsi_14", "macd_hist", "adx_14",
                "atr_pct", "return_3m", "volume_trend"):
        assert key in feats
    assert feats["price"] == pytest.approx(df["Close"].iloc[-1])
    # Uptrend → 50-DMA above 200-DMA (golden cross condition the agent checks).
    assert feats["sma_50"] > feats["sma_200"]


def test_compute_features_short_history_no_nan():
    df = _ohlcv([100.0, 101.0, 102.0, 101.0, 103.0])  # only 5 rows
    feats = ind.compute_technical_features(df)
    assert all(not (isinstance(v, float) and np.isnan(v)) for v in feats.values())


def test_compute_features_empty_raises():
    with pytest.raises(ValueError):
        ind.compute_technical_features(pd.DataFrame())
