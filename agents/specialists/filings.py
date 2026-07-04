"""Annual Report / Filings Agent (RAG).

Full RAG (ChromaDB + embeddings over downloaded annual reports, transcripts and
investor decks) lands in Phase 6. For now this agent reasons over the filing
snippets in the data bundle using the injected LLM (offline extractive by default),
so the interface and report section already exist end-to-end.
"""
from __future__ import annotations

from agents.base.agent import AgentContext, BaseAgent
from backend.app.schemas.common import AgentResult, Evidence, Signal, SignalDirection
from services.nlp import score_sentiment
from services.scoring import clamp


class FilingsRAGAgent(BaseAgent):
    name = "filings"
    default_weight = 0.8

    async def analyze(self, ctx: AgentContext) -> AgentResult:
        filings = ctx.bundle.filings
        if not filings:
            return AgentResult(
                agent=self.name, score=0.0, confidence=0.2,
                summary="No filings available for retrieval.",
            )

        guidance = filings.get("management_guidance", "")
        digest = await ctx.llm.summarize(
            guidance, instruction="Summarize management guidance and outlook in one line."
        )
        tone = clamp(score_sentiment(guidance))
        direction = (
            SignalDirection.bullish if tone > 0.05
            else SignalDirection.bearish if tone < -0.05
            else SignalDirection.neutral
        )
        signals = [
            Signal(
                label="Management guidance",
                direction=direction,
                detail=digest[:140] or "Guidance parsed from filings.",
                weight=0.7,
            )
        ]
        mood = "optimistic" if tone > 0.05 else "cautious" if tone < -0.05 else "balanced"
        summary = f"Management tone reads {mood}. {digest}".strip()
        return AgentResult(
            agent=self.name,
            score=tone,
            confidence=0.4,
            summary=summary,
            signals=signals,
            evidence=[Evidence(source="filing:management_guidance", snippet=guidance[:180])],
            metrics={"filings_guidance_tone": tone},
        )
