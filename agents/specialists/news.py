"""News Intelligence Agent — event extraction + financial sentiment (Phase 5).

Pipeline per headline:
1. **Sentiment** via the FinBERT-seam scorer (lexicon fallback) → [-1, 1].
2. **Event tagging** (results, M&A, legal, order-win, …) with an importance weight
   and a directional polarity hint that nudges the sentiment.
3. **Aggregate** into an importance-weighted score plus positive/negative/neutral
   fractions, and an overall importance score.

The LLM (offline extractive by default) writes a one-line digest for the summary.
"""
from __future__ import annotations

from agents.base.agent import AgentContext, BaseAgent
from backend.app.schemas.common import AgentResult, Evidence, Signal, SignalDirection
from services.nlp import score_sentiment
from services.nlp.events import classify_events
from services.scoring import clamp, mean


class NewsIntelligenceAgent(BaseAgent):
    name = "news"
    default_weight = 0.9

    async def analyze(self, ctx: AgentContext) -> AgentResult:
        items = ctx.bundle.news
        if not items:
            return AgentResult(
                agent=self.name, score=0.0, confidence=0.2, summary="No recent news found."
            )

        scored = [self._score_item(it) for it in items]

        # Importance-weighted aggregate sentiment.
        weights = [max(s["importance"], 0.2) for s in scored]
        agg = clamp(
            sum(s["adj_sentiment"] * w for s, w in zip(scored, weights, strict=True))
            / (sum(weights) or 1.0)
        )
        pos = sum(1 for s in scored if s["adj_sentiment"] > 0.1)
        neg = sum(1 for s in scored if s["adj_sentiment"] < -0.1)
        neu = len(scored) - pos - neg
        n = len(scored)

        signals, evidence = self._build_signals(scored)
        digest = await ctx.llm.summarize(
            " ".join(f"{s['title']}. {s['summary']}" for s in scored),
            instruction="Summarize the market-relevant news in one line.",
        )
        tone = "positive" if agg > 0.1 else "negative" if agg < -0.1 else "mixed"
        top_events = sorted({e for s in scored for e in s["events"]})
        events_str = f" Key themes: {', '.join(top_events)}." if top_events else ""
        summary = f"News flow is {tone} across {n} item(s).{events_str} {digest}".strip()

        return AgentResult(
            agent=self.name,
            score=agg,
            confidence=round(min(0.75, 0.35 + 0.05 * n), 3),
            summary=summary,
            signals=signals,
            evidence=evidence,
            metrics={
                "news_sentiment_avg": agg,
                "news_count": float(n),
                "news_positive_ratio": pos / n,
                "news_negative_ratio": neg / n,
                "news_neutral_ratio": neu / n,
                "news_importance": round(mean([s["importance"] for s in scored]), 4),
            },
        )

    @staticmethod
    def _score_item(item: dict) -> dict:
        text = f"{item.get('title', '')}. {item.get('summary', '')}"
        base = item.get("sentiment")
        if base is None:
            base = score_sentiment(text)
        tags = classify_events(text)
        importance = max((t.importance for t in tags), default=0.3)
        polarity = mean([t.polarity_hint for t in tags]) if tags else 0.0
        # Blend headline sentiment with the event's typical directional bias.
        adj = clamp(0.75 * base + 0.25 * polarity)
        return {
            "title": item.get("title", "")[:120],
            "summary": item.get("summary", ""),
            "url": item.get("url"),
            "source": item.get("source", "news"),
            "sentiment": base,
            "adj_sentiment": adj,
            "importance": importance,
            "events": [t.category for t in tags],
        }

    @staticmethod
    def _build_signals(scored: list[dict]) -> tuple[list[Signal], list[Evidence]]:
        signals: list[Signal] = []
        evidence: list[Evidence] = []
        # Surface the most important / most polarized items first.
        for s in sorted(scored, key=lambda x: (x["importance"], abs(x["adj_sentiment"])),
                        reverse=True)[:6]:
            direction = (
                SignalDirection.bullish if s["adj_sentiment"] > 0.1
                else SignalDirection.bearish if s["adj_sentiment"] < -0.1
                else SignalDirection.neutral
            )
            tag = f" [{', '.join(s['events'])}]" if s["events"] else ""
            signals.append(
                Signal(
                    label=s["title"][:70] + tag,
                    direction=direction,
                    detail=s["summary"][:140] or s["title"],
                    weight=round(s["importance"] + abs(s["adj_sentiment"]), 4),
                )
            )
            evidence.append(
                Evidence(source=s["source"], snippet=s["title"], url=s["url"])
            )
        return signals, evidence
