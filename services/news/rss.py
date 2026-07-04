"""NewsProvider — free live headlines via RSS (Phase 5).

Uses Google News RSS search (no API key, covers Indian financial press: ET, Business
Standard, Moneycontrol, Livemint, etc.). Fail-soft: if ``feedparser`` is missing, the
network is blocked, or no entries come back, ``fetch`` returns an empty list and the
caller keeps the deterministic synthetic news, so the pipeline never breaks.

The entry→item mapping is factored out (:meth:`_entries_to_items`) so it can be
unit-tested without any network access.
"""
from __future__ import annotations

import html
import re
import urllib.parse

from backend.app.core.logging import get_logger

logger = get_logger("services.news")

_TAG_RE = re.compile(r"<[^>]+>")


class NewsProvider:
    """Fetches recent headlines for a company from free RSS feeds."""

    def __init__(self, *, region: str = "IN", limit: int = 8) -> None:
        self._region = region
        self._limit = limit

    def _query_url(self, company_name: str, ticker: str) -> str:
        # Bias the query toward stock/financial coverage in the right region.
        market = "NSE" if self._region == "IN" else "stock"
        query = f'{company_name} {market} share OR stock'
        params = urllib.parse.urlencode(
            {"q": query, "hl": "en-IN", "gl": self._region, "ceid": f"{self._region}:en"}
        )
        return f"https://news.google.com/rss/search?{params}"

    def fetch(self, ticker: str, company_name: str) -> list[dict]:
        """Return up to ``limit`` news items, or [] on any failure."""
        try:
            import feedparser  # lazy: keeps the core dependency-light
        except ImportError:
            return []
        url = self._query_url(company_name, ticker)
        try:
            feed = feedparser.parse(url)
        except Exception as exc:
            logger.warning("news_fetch_failed", ticker=ticker, error=str(exc)[:160])
            return []

        entries = getattr(feed, "entries", []) or []
        if not entries:
            logger.info("news_empty", ticker=ticker)
            return []
        items = self._entries_to_items(entries, self._limit)
        logger.info("news_live", ticker=ticker, count=len(items))
        return items

    @staticmethod
    def _clean(text: str) -> str:
        return html.unescape(_TAG_RE.sub("", text or "")).strip()

    @classmethod
    def _entries_to_items(cls, entries: list, limit: int) -> list[dict]:
        """Map feed entries to bundle news items, de-duplicated by title."""
        items: list[dict] = []
        seen: set[str] = set()
        for e in entries:
            title = cls._clean(_attr(e, "title"))
            if not title or title.lower() in seen:
                continue
            seen.add(title.lower())
            summary = cls._clean(_attr(e, "summary")) or title
            source = _attr(_attr(e, "source", default=None) or {}, "title") or "Google News"
            items.append(
                {
                    "title": title,
                    "summary": summary,
                    "source": source,
                    "url": _attr(e, "link"),
                    "sentiment": None,  # computed by the News Agent (FinBERT/lexicon)
                }
            )
            if len(items) >= limit:
                break
        return items


def _attr(obj, key: str, default: str = ""):
    """Read a key from a feedparser entry (dict-like or attribute-like)."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)
