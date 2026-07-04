"""The shared data bundle passed to every agent.

Fetched once by the data service and handed to all specialists so they don't each
hit the network. In offline mode it is filled with deterministic synthetic figures
derived from the ticker, which keeps the whole pipeline runnable and reproducible
without any API keys.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class CompanyDataBundle:
    """All raw inputs a set of agents might need for one analysis."""

    ticker: str
    company_name: str
    market: str = "IN"
    is_synthetic: bool = True  # True when NO section came from a live provider
    # Per-section provenance: section name -> "live" | "synthetic".
    sources: dict[str, str] = field(default_factory=dict)

    # Fundamentals (latest + trends). Values are illustrative when synthetic.
    fundamentals: dict[str, float] = field(default_factory=dict)
    # Valuation multiples and peer/sector context.
    valuation: dict[str, float] = field(default_factory=dict)
    # Price series stats + technical indicators.
    technicals: dict[str, float] = field(default_factory=dict)
    # Recent news items: list of {title, summary, sentiment}.
    news: list[dict] = field(default_factory=list)
    # Social sentiment aggregates.
    social: dict[str, float] = field(default_factory=dict)
    # Macro environment indicators.
    macro: dict[str, float] = field(default_factory=dict)
    # Filing snippets for the RAG agent (title -> text).
    filings: dict[str, str] = field(default_factory=dict)
