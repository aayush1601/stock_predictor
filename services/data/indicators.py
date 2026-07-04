"""Technical indicators computed from an OHLCV DataFrame — pure pandas/numpy.

Implemented in-repo (no ``pandas-ta``) to avoid a heavy, frequently-broken
dependency and to keep the maths auditable. Every function takes a DataFrame with
columns ``Open, High, Low, Close, Volume`` (as returned by yfinance) and returns a
pandas Series aligned to the input index.

``compute_technical_features`` rolls the individual indicators up into the flat
``bundle.technicals`` dict the Technical Agent already consumes, so the live path is
a drop-in for the synthetic one.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# ── Trend / moving averages ──────────────────────────────────────────────


def sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window, min_periods=window).mean()


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


# ── Momentum ─────────────────────────────────────────────────────────────


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Wilder's RSI."""
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    out = 100 - 100 / (1 + rs)
    # Edge cases the ratio can't express: all-gains → 100, all-losses → 0, flat → 50.
    out[avg_loss == 0] = 100.0
    out[avg_gain == 0] = 0.0
    out[(avg_gain == 0) & (avg_loss == 0)] = 50.0
    return out.fillna(50.0)


def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """Return MACD line, signal line and histogram."""
    macd_line = ema(close, fast) - ema(close, slow)
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    hist = macd_line - signal_line
    return pd.DataFrame({"macd": macd_line, "signal": signal_line, "hist": hist})


# ── Volatility / range ───────────────────────────────────────────────────


def true_range(df: pd.DataFrame) -> pd.Series:
    prev_close = df["Close"].shift(1)
    ranges = pd.concat(
        [
            df["High"] - df["Low"],
            (df["High"] - prev_close).abs(),
            (df["Low"] - prev_close).abs(),
        ],
        axis=1,
    )
    return ranges.max(axis=1)


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    return true_range(df).ewm(alpha=1 / period, min_periods=period, adjust=False).mean()


def adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Average Directional Index — trend strength (not direction)."""
    up = df["High"].diff()
    down = -df["Low"].diff()
    plus_dm = np.where((up > down) & (up > 0), up, 0.0)
    minus_dm = np.where((down > up) & (down > 0), down, 0.0)
    tr = true_range(df)
    atr_ = tr.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    plus_di = 100 * pd.Series(plus_dm, index=df.index).ewm(
        alpha=1 / period, adjust=False
    ).mean() / atr_.replace(0.0, np.nan)
    minus_di = 100 * pd.Series(minus_dm, index=df.index).ewm(
        alpha=1 / period, adjust=False
    ).mean() / atr_.replace(0.0, np.nan)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0.0, np.nan)
    return dx.ewm(alpha=1 / period, min_periods=period, adjust=False).mean().fillna(0.0)


def bollinger(close: pd.Series, window: int = 20, num_std: float = 2.0) -> pd.DataFrame:
    mid = sma(close, window)
    std = close.rolling(window, min_periods=window).std()
    return pd.DataFrame({"mid": mid, "upper": mid + num_std * std, "lower": mid - num_std * std})


# ── Volume ───────────────────────────────────────────────────────────────


def obv(df: pd.DataFrame) -> pd.Series:
    """On-Balance Volume."""
    direction = np.sign(df["Close"].diff().fillna(0.0))
    return (direction * df["Volume"]).cumsum()


def vwap(df: pd.DataFrame) -> pd.Series:
    typical = (df["High"] + df["Low"] + df["Close"]) / 3
    cum_vol = df["Volume"].cumsum().replace(0.0, np.nan)
    return (typical * df["Volume"]).cumsum() / cum_vol


# ── Rollup → bundle.technicals ───────────────────────────────────────────


def compute_technical_features(df: pd.DataFrame) -> dict[str, float]:
    """Collapse a price history into the flat feature dict agents consume.

    Robust to short histories: values are taken from the last valid row and NaNs
    are replaced with neutral defaults.
    """
    if df is None or df.empty:
        raise ValueError("empty price history")

    close = df["Close"].astype(float)
    price = float(close.iloc[-1])
    sma50 = sma(close, 50).iloc[-1]
    sma200 = sma(close, 200).iloc[-1]
    # Fall back to shorter windows when history is too short for 200-DMA.
    if np.isnan(sma200):
        sma200 = sma(close, min(len(close), 100)).iloc[-1]
    if np.isnan(sma50):
        sma50 = sma(close, min(len(close), 20)).iloc[-1]

    macd_hist = macd(close)["hist"].iloc[-1]
    rsi14 = rsi(close).iloc[-1]
    adx14 = adx(df).iloc[-1]
    atr14 = atr(df).iloc[-1]
    high_52w = float(close.tail(252).max())
    low_52w = float(close.tail(252).min())
    ret_3m = price / float(close.iloc[-63]) - 1 if len(close) > 63 else 0.0
    vol = df["Volume"].astype(float)
    vol_recent = vol.tail(20).mean()
    vol_base = vol.tail(60).mean()
    volume_trend = (vol_recent / vol_base - 1) if vol_base else 0.0

    def clean(x: float, default: float) -> float:
        return float(x) if x is not None and not np.isnan(x) else default

    return {
        "price": price,
        "sma_50": clean(sma50, price),
        "sma_200": clean(sma200, price),
        "rsi_14": clean(rsi14, 50.0),
        "macd_hist": clean(macd_hist, 0.0),
        "adx_14": clean(adx14, 20.0),
        "atr_pct": clean(atr14 / price if price else 0.0, 0.02),
        "pct_from_52w_high": clean(price / high_52w - 1 if high_52w else 0.0, 0.0),
        "pct_from_52w_low": clean(price / low_52w - 1 if low_52w else 0.0, 0.0),
        "return_3m": clean(ret_3m, 0.0),
        "volume_trend": clean(volume_trend, 0.0),
        "obv": clean(obv(df).iloc[-1], 0.0),
        "vwap": clean(vwap(df).iloc[-1], price),
    }
