"""Tests for synthetic generation, the Yahoo mapping, and provider fallback."""
import pytest

from services.data import synthetic
from services.data.market_data import MarketDataService
from services.data.yahoo import YahooProvider


def test_synthetic_bundle_is_deterministic_and_complete():
    b1 = synthetic.build_synthetic_bundle("TCS")
    b2 = synthetic.build_synthetic_bundle("TCS")
    assert b1.fundamentals == b2.fundamentals
    assert b1.is_synthetic is True
    for section in ("fundamentals", "valuation", "technicals", "news", "social", "macro"):
        assert b1.sources[section] == "synthetic"


def test_yahoo_debt_to_equity_percent_conversion():
    p = YahooProvider()
    # yfinance reports D/E as a percentage (e.g. 45.0 → 0.45).
    fundamentals = p._map_fundamentals({"debtToEquity": 45.0}, "TCS", warnings=[])
    assert fundamentals["debt_to_equity"] == pytest.approx(0.45)


def test_yahoo_missing_fields_fall_back_to_synthetic_values():
    p = YahooProvider()
    warnings: list[str] = []
    f = p._map_fundamentals({}, "TCS", warnings)  # empty info
    # Missing ROE falls back to the deterministic synthetic value and is flagged.
    assert f["roe"] == synthetic.fundamentals("TCS")["roe"]
    assert "roe_missing" in warnings


def test_yahoo_valuation_flags_sector_pe_approximation():
    p = YahooProvider()
    warnings: list[str] = []
    v = p._map_valuation({"trailingPE": 30.0}, {}, "TCS", warnings)
    assert v["pe"] == 30.0
    assert "sector_pe_approximate" in warnings


def test_yahoo_symbol_construction():
    p = YahooProvider(suffix=".NS")
    assert p._symbol("TCS", "IN") == "TCS.NS"
    assert p._symbol("AAPL", "US") == "AAPL"
    assert p._symbol("^NSEI", "IN") == "^NSEI"  # index untouched


async def test_service_synthetic_mode_never_hits_network():
    svc = MarketDataService(use_live=False)
    bundle = await svc.get_bundle("RELIANCE", "IN")
    assert bundle.is_synthetic is True
    assert bundle.company_name


async def test_service_live_mode_falls_back_when_unavailable(monkeypatch):
    # Force the provider to fail → service must return a valid synthetic bundle.
    svc = MarketDataService(use_live=True)
    monkeypatch.setattr(svc._provider, "build_bundle", lambda *a, **k: None)
    bundle = await svc.get_bundle("INFY", "IN")
    assert bundle.is_synthetic is True
    assert bundle.technicals and bundle.fundamentals
