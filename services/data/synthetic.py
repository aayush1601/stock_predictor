"""Deterministic synthetic data generation.

Seeded from a stable hash of the ticker so the same ticker always yields the same
figures — this powers the offline default and the reproducible test suite. Each
section is a standalone function so the live provider can reuse the sections it does
*not* fetch (news, social, macro, filings) while overriding the ones it does
(price/technicals, fundamentals, valuation).
"""
from __future__ import annotations

import hashlib
import math

from agents.base.bundle import CompanyDataBundle

_KNOWN_NAMES: dict[str, str] = {
    "TCS": "Tata Consultancy Services Ltd",
    "RELIANCE": "Reliance Industries Ltd",
    "INFY": "Infosys Ltd",
    "HDFCBANK": "HDFC Bank Ltd",
    "ICICIBANK": "ICICI Bank Ltd",
    "WIPRO": "Wipro Ltd",
    "AAPL": "Apple Inc",
    "MSFT": "Microsoft Corp",
}


def known_name(ticker: str) -> str:
    return _KNOWN_NAMES.get(ticker, f"{ticker} Ltd")


def seed(ticker: str) -> float:
    """Stable float in [0, 1) derived from the ticker (deterministic)."""
    digest = hashlib.sha256(ticker.encode()).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def spread(s: float, low: float, high: float, phase: float = 0.0) -> float:
    """Map a seed to a value in [low, high] via a smooth deterministic curve."""
    x = (math.sin((s * 12.9898 + phase) * math.pi) + 1) / 2
    return round(low + x * (high - low), 4)


def fundamentals(ticker: str) -> dict[str, float]:
    s = seed(ticker)
    return {
        "revenue_growth_yoy": spread(s, -0.05, 0.25, 0.1),
        "net_profit_growth_yoy": spread(s, -0.10, 0.30, 0.2),
        "eps_growth_yoy": spread(s, -0.10, 0.28, 0.3),
        "operating_margin": spread(s, 0.05, 0.35, 0.4),
        "net_margin": spread(s, 0.03, 0.28, 0.5),
        "roe": spread(s, 0.05, 0.35, 0.6),
        "roce": spread(s, 0.06, 0.32, 0.7),
        "debt_to_equity": spread(s, 0.0, 2.0, 0.8),
        "interest_coverage": spread(s, 1.0, 15.0, 0.9),
        "current_ratio": spread(s, 0.7, 3.0, 1.0),
        "quick_ratio": spread(s, 0.5, 2.5, 1.1),
        "free_cash_flow_margin": spread(s, -0.05, 0.25, 1.2),
        "promoter_holding": spread(s, 0.25, 0.75, 1.3),
        "institutional_holding": spread(s, 0.10, 0.45, 1.4),
        "dividend_yield": spread(s, 0.0, 0.04, 1.5),
    }


def valuation(ticker: str) -> dict[str, float]:
    s = seed(ticker)
    return {
        "pe": spread(s, 8.0, 45.0, 2.0),
        "sector_pe": spread(s, 15.0, 30.0, 2.05),
        "pb": spread(s, 1.0, 9.0, 2.1),
        "ev_ebitda": spread(s, 6.0, 28.0, 2.2),
        "peg": spread(s, 0.5, 3.0, 2.3),
        "price_to_sales": spread(s, 1.0, 12.0, 2.4),
        "dcf_upside": spread(s, -0.30, 0.40, 2.5),
        "margin_of_safety": spread(s, -0.30, 0.40, 2.55),
    }


def technicals(ticker: str) -> dict[str, float]:
    s = seed(ticker)
    return {
        "price": spread(s, 100.0, 4000.0, 3.0),
        "sma_50": spread(s, 100.0, 4000.0, 3.05),
        "sma_200": spread(s, 100.0, 4000.0, 3.1),
        "rsi_14": spread(s, 25.0, 80.0, 3.2),
        "macd_hist": spread(s, -20.0, 20.0, 3.3),
        "adx_14": spread(s, 10.0, 45.0, 3.4),
        "atr_pct": spread(s, 0.01, 0.06, 3.5),
        "pct_from_52w_high": spread(s, -0.45, -0.01, 3.6),
        "pct_from_52w_low": spread(s, 0.02, 0.80, 3.7),
        "return_3m": spread(s, -0.20, 0.30, 3.8),
        "volume_trend": spread(s, -0.30, 0.40, 3.9),
    }


def social(ticker: str) -> dict[str, float]:
    s = seed(ticker)
    return {
        "bullish_ratio": spread(s, 0.25, 0.75, 4.0),
        "message_volume_z": spread(s, -1.5, 2.5, 4.1),
    }


def macro(ticker: str) -> dict[str, float]:
    s = seed(ticker)
    return {
        "repo_rate": 0.065,
        "cpi_inflation": spread(s, 0.03, 0.07, 5.0),
        "gdp_growth": spread(s, 0.05, 0.08, 5.1),
        "usd_inr_trend": spread(s, -0.05, 0.05, 5.2),
        "fii_flow_z": spread(s, -2.0, 2.0, 5.3),
        "sector_momentum": spread(s, -0.20, 0.30, 5.4),
    }


def news(ticker: str) -> list[dict]:
    s = seed(ticker)
    pos = s > 0.5
    return [
        {
            "title": f"{ticker} reports quarterly results",
            "summary": (
                f"{ticker} posted {'better-than-expected' if pos else 'in-line'} revenue "
                "with management flagging strong order momentum and margin expansion."
            ),
            "sentiment": 0.4 if pos else 0.05,
        },
        {
            "title": f"Analysts revise {ticker} target",
            "summary": (
                f"Brokerages {'raised' if pos else 'trimmed'} their price target on "
                f"{ticker} citing demand outlook and valuation."
            ),
            "sentiment": 0.3 if pos else -0.2,
        },
    ]


def filings(ticker: str) -> dict[str, str]:
    """A multi-section, annual-report-style document (deterministic by ticker).

    Rich enough for the RAG pipeline to chunk and retrieve distinct passages for
    guidance / risk / capex / moat / governance questions. Tone flips with the seed
    so bullish and bearish companies read differently.
    """
    name = known_name(ticker)
    s = seed(ticker)
    upbeat = s > 0.5
    growth = "mid-to-high teens" if upbeat else "low single digits"
    demand = "robust and broad-based" if upbeat else "soft and uneven"
    margin = "expand on operating leverage" if upbeat else "remain under pressure"

    return {
        "management_discussion": (
            f"Management Discussion and Analysis. {name} delivered a resilient "
            f"performance during the year. Demand across our core segments was {demand}. "
            f"Management expects revenue to grow at {growth} over the medium term as we "
            f"deepen client relationships and expand our addressable market. Operating "
            f"margins are expected to {margin} through the coming fiscal year."
        ),
        "outlook_and_guidance": (
            f"Outlook and Guidance. The Board remains {'confident' if upbeat else 'cautious'} "
            f"about the demand environment. We guide to {growth} topline growth with a "
            f"stable-to-improving margin trajectory. Order pipeline and deal wins "
            f"{'support' if upbeat else 'do not yet fully support'} our growth ambition. "
            f"We reaffirm our commitment to disciplined capital allocation and shareholder returns."
        ),
        "risk_factors": (
            "Risk Factors. Our business is exposed to macroeconomic volatility, "
            "currency fluctuation (notably USD-INR), input-cost inflation and "
            "intensifying competition. Client concentration and delayed decision-making "
            "could impact near-term revenue. Regulatory changes and cyber-security "
            "threats represent additional risks that management actively monitors and mitigates."
        ),
        "capex_and_expansion": (
            f"Capital Expenditure and Expansion. During the year {name} invested in new "
            "capacity, technology platforms and talent. "
            f"We {'accelerated' if upbeat else 'moderated'} "
            f"capex to fund expansion into new geographies and adjacent product lines. "
            f"Planned capital expenditure for the next year is aimed at capacity, automation "
            f"and research and development."
        ),
        "competitive_advantage": (
            f"Competitive Strengths. {name}'s moat rests on scale, a differentiated "
            f"delivery model, long-standing client relationships and a strong balance sheet. "
            f"Our brand, domain expertise and investment in innovation provide durable "
            f"pricing power and high switching costs relative to peers."
        ),
        "corporate_governance": (
            f"Corporate Governance. The Board comprises a majority of independent directors "
            f"with robust audit, risk and nomination committees. {name} maintains high "
            f"standards of disclosure, internal controls and ethics. Promoter holding is "
            f"stable and there is no material pledge of promoter shares."
        ),
    }


def build_synthetic_bundle(ticker: str, market: str = "IN") -> CompanyDataBundle:
    """Full offline bundle with every section synthetic."""
    return CompanyDataBundle(
        ticker=ticker,
        company_name=known_name(ticker),
        market=market,
        is_synthetic=True,
        sources={k: "synthetic" for k in
                 ("fundamentals", "valuation", "technicals", "news", "social", "macro", "filings")},
        fundamentals=fundamentals(ticker),
        valuation=valuation(ticker),
        technicals=technicals(ticker),
        news=news(ticker),
        social=social(ticker),
        macro=macro(ticker),
        filings=filings(ticker),
    )
