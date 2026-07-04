"""Tests for the Phase 5 news pipeline (events, RSS mapping, News Agent)."""

from agents.base.agent import AgentContext
from agents.base.bundle import CompanyDataBundle
from agents.specialists.news import NewsIntelligenceAgent
from backend.app.llm.offline import OfflineLLMClient
from services.news.rss import NewsProvider
from services.nlp.events import classify_events, importance_of


# ── Event classifier ─────────────────────────────────────────────────────
def test_classify_results_and_mna():
    assert "results" in [t.category for t in classify_events("Infosys Q2 results beat estimates")]
    assert "mna" in [t.category for t in classify_events("Reliance to acquire rival firm")]


def test_classify_legal_is_negative_bias():
    tags = classify_events("SEBI opens probe into company for fraud")
    cats = {t.category for t in tags}
    assert "legal" in cats
    assert next(t for t in tags if t.category == "legal").polarity_hint < 0


def test_classify_empty_and_none():
    assert classify_events("") == []
    assert importance_of("random text with no finance events") == 0.0


def test_word_boundary_avoids_false_match():
    # "ban" should not match inside "urban" (word-boundary rule).
    assert "policy" not in [t.category for t in classify_events("Urban demand rises")]


# ── RSS entry mapping (no network) ───────────────────────────────────────
def test_entries_to_items_cleans_dedupes_and_caps():
    entries = [
        {"title": "TCS wins <b>large</b> order", "summary": "A &amp; B deal",
         "link": "http://x/1", "source": {"title": "ET"}},
        {"title": "TCS wins large order", "summary": "dup title diff markup",
         "link": "http://x/2"},  # duplicate title → dropped
        {"title": "TCS Q2 results", "summary": "profit up", "link": "http://x/3"},
    ]
    items = NewsProvider._entries_to_items(entries, limit=5)
    assert len(items) == 2
    assert items[0]["title"] == "TCS wins large order"      # tags stripped
    assert items[0]["summary"] == "A & B deal"              # entities unescaped
    assert items[0]["source"] == "ET"
    assert items[0]["sentiment"] is None                    # agent computes it


def test_news_provider_empty_entries_returns_empty():
    assert NewsProvider._entries_to_items([], limit=5) == []


def test_news_query_url_is_wellformed():
    url = NewsProvider(region="IN")._query_url("Tata Consultancy Services Ltd", "TCS")
    assert url.startswith("https://news.google.com/rss/search?")
    assert "Tata" in url and "gl=IN" in url


# ── News Agent ───────────────────────────────────────────────────────────
def _ctx(news: list[dict]) -> AgentContext:
    bundle = CompanyDataBundle(ticker="TCS", company_name="TCS Ltd", news=news)
    return AgentContext(ticker="TCS", horizon_days=30, market="IN",
                        bundle=bundle, llm=OfflineLLMClient())


async def test_news_agent_positive_flow():
    news = [
        {"title": "TCS Q2 profit beats estimates", "summary": "strong growth and margin",
         "sentiment": None, "url": "http://x/1", "source": "ET"},
        {"title": "TCS wins large order from bank", "summary": "bags deal, order book grows",
         "sentiment": None, "url": "http://x/2", "source": "BS"},
    ]
    res = await NewsIntelligenceAgent().analyze(_ctx(news))
    assert res.score > 0
    assert res.metrics["news_count"] == 2.0
    assert 0 <= res.metrics["news_positive_ratio"] <= 1
    assert res.signals and res.evidence
    assert res.evidence[0].url


async def test_news_agent_negative_flow():
    news = [
        {"title": "SEBI probe into company over fraud", "summary": "regulatory penalty likely",
         "sentiment": None, "url": None, "source": "news"},
        {"title": "Brokerage downgrades stock", "summary": "cuts target on weak demand",
         "sentiment": None, "url": None, "source": "news"},
    ]
    res = await NewsIntelligenceAgent().analyze(_ctx(news))
    assert res.score < 0


async def test_news_agent_empty():
    res = await NewsIntelligenceAgent().analyze(_ctx([]))
    assert res.score == 0.0
    assert res.confidence <= 0.3
