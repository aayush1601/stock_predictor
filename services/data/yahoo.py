"""YahooProvider — live market data via yfinance (Phase 3).

Fetches real OHLCV history and fundamentals for NSE/BSE (and US) tickers, computes
technical indicators in-repo, and maps yfinance's ``.info`` fields onto the bundle's
fundamentals/valuation schema. Anything yfinance does not provide (news, social,
macro, filings) is left to the synthetic module so those sections still populate —
each section's provenance is recorded in ``bundle.sources``.

The provider is deliberately fail-soft: any import, network or data error results in
``build_bundle`` returning ``None`` so the caller falls back to synthetic data. This
is what lets the platform run in restricted/offline environments unchanged.
"""
from __future__ import annotations

from agents.base.bundle import CompanyDataBundle
from backend.app.core.logging import get_logger

from . import synthetic

logger = get_logger("services.yahoo")

# yfinance debtToEquity is reported as a percentage (e.g. 30.5 → 0.305).
_PCT_FIELDS = {"debtToEquity"}


class YahooProvider:
    """Live data provider. Returns None on any failure (caller falls back)."""

    def __init__(self, *, suffix: str = ".NS", period: str = "1y") -> None:
        self._suffix = suffix
        self._period = period

    def _symbol(self, ticker: str, market: str) -> str:
        if market.upper() == "US" or "." in ticker or ticker.startswith("^"):
            return ticker
        return f"{ticker}{self._suffix}"

    def build_bundle(self, ticker: str, market: str = "IN") -> CompanyDataBundle | None:
        try:
            import yfinance as yf  # lazy: core stays offline-capable

            from .indicators import compute_technical_features
        except ImportError:
            return None

        symbol = self._symbol(ticker, market)
        try:
            tkr = yf.Ticker(symbol)
            history = tkr.history(period=self._period)
            if history is None or history.empty:
                logger.info("yahoo_empty_history", symbol=symbol)
                return None
            info: dict = getattr(tkr, "info", {}) or {}
        except Exception as exc:  # network / proxy / rate-limit / parse
            logger.warning("yahoo_fetch_failed", symbol=symbol, error=str(exc)[:160])
            return None

        try:
            technicals = compute_technical_features(history)
        except Exception as exc:
            logger.warning("yahoo_indicator_failed", symbol=symbol, error=str(exc)[:160])
            return None

        warnings: list[str] = []
        fundamentals = self._map_fundamentals(info, ticker, warnings)
        valuation = self._map_valuation(info, technicals, ticker, warnings)
        name = info.get("longName") or info.get("shortName") or synthetic.known_name(ticker)

        logger.info("bundle_live", symbol=symbol, rows=len(history), name=name)
        return CompanyDataBundle(
            ticker=ticker,
            company_name=name,
            market=market,
            is_synthetic=False,
            sources={
                "technicals": "live",
                "fundamentals": "live" if not warnings else "live/partial",
                "valuation": "live/partial",
                "news": "synthetic",
                "social": "synthetic",
                "macro": "synthetic",
                "filings": "synthetic",
            },
            technicals=technicals,
            fundamentals=fundamentals,
            valuation=valuation,
            # Sections yfinance does not cover — reuse deterministic synthetic ones.
            news=synthetic.news(ticker),
            social=synthetic.social(ticker),
            macro=synthetic.macro(ticker),
            filings=synthetic.filings(ticker),
        )

    # ── mapping helpers ──────────────────────────────────────────────────
    @staticmethod
    def _get(info: dict, key: str, default: float) -> float:
        val = info.get(key)
        if val is None:
            return default
        try:
            val = float(val)
        except (TypeError, ValueError):
            return default
        return val / 100.0 if key in _PCT_FIELDS else val

    def _map_fundamentals(self, info: dict, ticker: str, warnings: list[str]) -> dict[str, float]:
        # Start from synthetic so every key exists; overwrite with live where present.
        base = synthetic.fundamentals(ticker)
        rev = self._get(info, "totalRevenue", 0.0)
        fcf = self._get(info, "freeCashflow", 0.0)
        live = {
            "revenue_growth_yoy": self._get(info, "revenueGrowth", base["revenue_growth_yoy"]),
            "net_profit_growth_yoy": self._get(
                info, "earningsGrowth", base["net_profit_growth_yoy"]
            ),
            "eps_growth_yoy": self._get(info, "earningsQuarterlyGrowth", base["eps_growth_yoy"]),
            "operating_margin": self._get(info, "operatingMargins", base["operating_margin"]),
            "net_margin": self._get(info, "profitMargins", base["net_margin"]),
            "roe": self._get(info, "returnOnEquity", base["roe"]),
            "debt_to_equity": self._get(info, "debtToEquity", base["debt_to_equity"]),
            "current_ratio": self._get(info, "currentRatio", base["current_ratio"]),
            "quick_ratio": self._get(info, "quickRatio", base["quick_ratio"]),
            "dividend_yield": self._get(info, "dividendYield", base["dividend_yield"]),
            "institutional_holding": self._get(
                info, "heldPercentInstitutions", base["institutional_holding"]
            ),
            "promoter_holding": self._get(info, "heldPercentInsiders", base["promoter_holding"]),
            "free_cash_flow_margin": (fcf / rev) if rev else base["free_cash_flow_margin"],
        }
        base.update(live)
        if "returnOnEquity" not in info:
            warnings.append("roe_missing")
        return base

    def _map_valuation(
        self, info: dict, technicals: dict[str, float], ticker: str, warnings: list[str]
    ) -> dict[str, float]:
        base = synthetic.valuation(ticker)
        pe = self._get(info, "trailingPE", base["pe"])
        live = {
            "pe": pe,
            "pb": self._get(info, "priceToBook", base["pb"]),
            "ev_ebitda": self._get(info, "enterpriseToEbitda", base["ev_ebitda"]),
            "peg": self._get(info, "trailingPegRatio", base["peg"]),
            "price_to_sales": self._get(
                info, "priceToSalesTrailing12Months", base["price_to_sales"]
            ),
        }
        # Sector PE is not exposed by yfinance for free — approximate until a peer
        # service exists (later phase). Flag it so the report stays honest.
        live["sector_pe"] = base["sector_pe"]
        warnings.append("sector_pe_approximate")
        base.update(live)
        return base
