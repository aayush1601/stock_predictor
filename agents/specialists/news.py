"""News Intelligence Agent — event extraction + financial sentiment.

Uses the injected LLM client (offline extractive by default) to summarize, and a
lexicon-based sentiment fallback. When FinBERT is installed (Phase 5) the sentiment
scorer is swapped for the transformer without touching this agent.
"""
from __future__ import annotations

from agents.base.agent import AgentContext, BaseAgent
from backend.app.schemas.common import AgentResult, Evidence, Signal, SignalDirection
from services.nlp import score_sentiment
from services.scoring import clamp, mean


class NewsIntelligenceAgent(BaseAgent):
    name = "news"
    default_weight = 0.9

    async def analyze(self, ctx: AgentContext) -> AgentResult:
        items = ctx.bundle.news
        if not items:
            return AgentResult(
                agent=self.name,
                score=0.0,
                confidence=0.2,
                summary="No recent news found.",
            )

        sentiments: list[float] = []
        signals: list[Signal] = []
        evidence: list[Evidence] = []
        for item in items:
            text = f"{item['title']}. {item.get('summary', '')}"
            s = item.get("sentiment")
            if s is None:
                s = score_sentiment(text)
            sentiments.append(s)
            direction = (
                SignalDirection.bullish
                if s > 0.1
                else SignalDirection.bearish
                if s < -0.1
                else SignalDirection.neutral
            )
            signals.append(
                Signal(label=item["title"][:60], direction=direction,
                       detail=item.get("summary", "")[:140], weight=abs(s) + 0.2)
            )
            evidence.append(Evidence(source="news", snippet=item["title"]))

        avg = clamp(mean(sentiments))
        # Fold in an LLM one-line digest (offline extractive summarizer by default).
        digest_input = " ".join(f"{i['title']}. {i.get('summary','')}" for i in items)
        digest = await ctx.llm.summarize(
            digest_input, instruction="Summarize the market-relevant news in one line."
        )
        tone = "positive" if avg > 0.1 else "negative" if avg < -0.1 else "mixed"
        summary = f"Recent news flow is {tone}. {digest}".strip()

        return AgentResult(
            agent=self.name,
            score=avg,
            confidence=0.5,
            summary=summary,
            signals=signals,
            evidence=evidence,
            metrics={
                "news_sentiment_avg": avg,
                "news_count": float(len(items)),
                "news_positive_ratio": sum(1 for s in sentiments if s > 0.1) / len(sentiments),
            },
        )
