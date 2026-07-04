"""PriceService — OHLCV candles for the dashboard chart.

Live via yfinance when reachable; otherwise a *deterministic* synthetic random walk
seeded from the ticker (so the same ticker always yields the same chart). This backs
the candlestick chart with the same live-or-offline philosophy as the rest of the
platform.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np

from backend.app.core.logging import get_logger
from services.data import synthetic

logger = get_logger("services.prices")


class PriceService:
    def __init__(self, *, yfinance_suffix: str = ".NS", use_live: bool = True) -> None:
        self._suffix = yfinance_suffix
        self._use_live = use_live

    def get_candles(self, ticker: str, market: str = "IN", days: int = 180) -> dict:
        """Return ``{ticker, currency, is_synthetic, candles:[{time,open,high,low,close,volume}]}``."""
        if self._use_live:
            live = self._try_live(ticker, market, days)
            if live is not None:
                return live
        return self._synthetic(ticker, market, days)

    def _try_live(self, ticker: str, market: str, days: int) -> dict | None:
        try:
            import yfinance as yf
        except ImportError:
            return None
        symbol = ticker if (market.upper() == "US" or "." in ticker or ticker.startswith("^")) \
            else f"{ticker}{self._suffix}"
        try:
            hist = yf.Ticker(symbol).history(period=f"{max(days, 5)}d")
            if hist is None or hist.empty:
                return None
            candles = [
                {
                    "time": idx.strftime("%Y-%m-%d"),
                    "open": round(float(r["Open"]), 2),
                    "high": round(float(r["High"]), 2),
                    "low": round(float(r["Low"]), 2),
                    "close": round(float(r["Close"]), 2),
                    "volume": int(r["Volume"]),
                }
                for idx, r in hist.tail(days).iterrows()
            ]
            return {"ticker": ticker, "currency": "INR" if market == "IN" else "USD",
                    "is_synthetic": False, "candles": candles}
        except Exception as exc:
            logger.warning("prices_live_failed", ticker=ticker, error=str(exc)[:140])
            return None

    def _synthetic(self, ticker: str, market: str, days: int) -> dict:
        seed_int = int.from_bytes(ticker.encode()[:8].ljust(8, b"0"), "big") % (2**32)
        rng = np.random.default_rng(seed_int)
        start_price = synthetic.technicals(ticker)["price"]
        # Geometric random walk with mild drift + a stable annualized vol.
        mu, sigma = 0.0004, 0.018
        prices = [start_price]
        for _ in range(days):
            prices.append(prices[-1] * float(np.exp(rng.normal(mu, sigma))))
        prices = prices[1:]

        candles = []
        start = date.today() - timedelta(days=days)
        prev_close = start_price
        for i, close in enumerate(prices):
            d = start + timedelta(days=i)
            if d.weekday() >= 5:  # skip weekends for realism
                continue
            high = max(prev_close, close) * (1 + abs(rng.normal(0, 0.004)))
            low = min(prev_close, close) * (1 - abs(rng.normal(0, 0.004)))
            vol = int(abs(rng.normal(1_000_000, 300_000)))
            candles.append({
                "time": d.strftime("%Y-%m-%d"),
                "open": round(prev_close, 2), "high": round(high, 2),
                "low": round(low, 2), "close": round(close, 2), "volume": vol,
            })
            prev_close = close
        return {"ticker": ticker, "currency": "INR" if market == "IN" else "USD",
                "is_synthetic": True, "candles": candles}
