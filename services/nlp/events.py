"""Financial event classification.

Rule-based tagging of a headline/summary into the event categories an equity analyst
cares about, each with an *importance* weight and a *polarity hint*. This turns raw
news into structured signals (e.g. "acquisition", "lawsuit") the News Agent can
surface and weight — independent of, and complementary to, the sentiment score.

Rule-based (not ML) on purpose: it's transparent, deterministic and needs no model.
A learned classifier can replace :func:`classify_events` later without changing callers.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EventCategory:
    name: str
    importance: float          # 0..1, how much this event type usually moves a stock
    polarity_hint: float       # -1..1, typical directional bias of the event type
    patterns: tuple[str, ...]


# Order matters only for readability; all categories are evaluated.
_CATEGORIES: tuple[EventCategory, ...] = (
    EventCategory("results", 0.8, 0.0,
                  ("q1", "q2", "q3", "q4", "quarterly", "results", "earnings",
                   "profit", "net profit", "revenue", "topline", "bottom line")),
    EventCategory("guidance", 0.7, 0.0,
                  ("guidance", "outlook", "forecast", "expects", "raises target",
                   "cuts target", "target price")),
    EventCategory("mna", 0.9, 0.3,
                  ("acquire", "acquisition", "merger", "merges", "takeover", "buyout",
                   "stake buy", "acquires")),
    EventCategory("management", 0.6, 0.0,
                  ("ceo", "cfo", "resign", "resigns", "steps down", "appoint",
                   "appoints", "managing director", "board")),
    EventCategory("legal", 0.8, -0.5,
                  ("lawsuit", "sues", "probe", "investigation", "penalty", "fine",
                   "sebi", "cci", "fraud", "raid", "notice")),
    EventCategory("expansion", 0.6, 0.4,
                  ("expansion", "expands", "new plant", "capex", "capacity",
                   "greenfield", "factory", "facility")),
    EventCategory("partnership", 0.5, 0.3,
                  ("partnership", "partners", "collaboration", "tie-up", "joint venture",
                   "jv", "mou", "deal with")),
    EventCategory("order_win", 0.7, 0.5,
                  ("order win", "bags order", "wins order", "contract", "bags deal",
                   "large deal", "order book")),
    EventCategory("policy", 0.6, 0.0,
                  ("government", "policy", "tariff", "duty", "regulation", "budget",
                   "rbi", "gst", "ban", "subsidy")),
    EventCategory("rating", 0.6, 0.0,
                  ("upgrade", "downgrade", "outperform", "underperform", "buy rating",
                   "sell rating", "overweight", "reiterates")),
    EventCategory("supply_chain", 0.5, -0.3,
                  ("supply", "shortage", "disruption", "recall", "input cost",
                   "raw material")),
)


@dataclass(frozen=True, slots=True)
class EventTag:
    category: str
    importance: float
    polarity_hint: float


def classify_events(text: str) -> list[EventTag]:
    """Return the event categories a headline matches (may be empty or multiple)."""
    if not text:
        return []
    lowered = text.lower()
    tags: list[EventTag] = []
    for cat in _CATEGORIES:
        if any(_matches(kw, lowered) for kw in cat.patterns):
            tags.append(EventTag(cat.name, cat.importance, cat.polarity_hint))
    return tags


def _matches(keyword: str, text: str) -> bool:
    # Word-boundary match for single tokens; substring for multi-word phrases.
    if " " in keyword:
        return keyword in text
    return re.search(rf"\b{re.escape(keyword)}\b", text) is not None


def importance_of(text: str) -> float:
    """Max importance across matched events (0 if none)."""
    tags = classify_events(text)
    return max((t.importance for t in tags), default=0.0)
