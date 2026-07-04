"""MarketDataService — assembles a :class:`CompanyDataBundle` for a ticker.

Strategy (Phase 3):
1. Try :class:`YahooProvider` for live OHLCV + fundamentals (unless disabled).
2. On any failure — no yfinance, blocked network, unknown ticker, empty history —
   fall back to the deterministic synthetic bundle so the pipeline always runs.

Results are optionally memoized via the injected cache to avoid re-fetching within
the TTL window.
"""
from __future__ import annotations

from agents.base.bundle import CompanyDataBundle
from backend.app.core.logging import get_logger
from services.news import NewsProvider

from . import synthetic
from .yahoo import YahooProvider

logger = get_logger("services.market_data")


class MarketDataService:
    """Fetches (live) or synthesizes (offline) all raw inputs for an analysis."""

    def __init__(self, *, yfinance_suffix: str = ".NS", use_live: bool = True) -> None:
        self._use_live = use_live
        self._provider = YahooProvider(suffix=yfinance_suffix)
        self._news = NewsProvider()

    async def get_bundle(self, ticker: str, market: str = "IN") -> CompanyDataBundle:
        """Return a populated data bundle. Never raises for unknown tickers."""
        bundle: CompanyDataBundle | None = None
        if self._use_live:
            bundle = self._provider.build_bundle(ticker, market)
            if bundle is None:
                logger.info("falling_back_to_synthetic", ticker=ticker)
        if bundle is None:
            bundle = synthetic.build_synthetic_bundle(ticker, market)

        if self._use_live:
            self._enrich_news(bundle)
        return bundle

    def _enrich_news(self, bundle: CompanyDataBundle) -> None:
        """Replace synthetic news with live headlines when available."""
        items = self._news.fetch(bundle.ticker, bundle.company_name)
        if items:
            bundle.news = items
            bundle.sources["news"] = "live"
