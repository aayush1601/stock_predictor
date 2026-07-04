"""Annual Report / Filings Agent — real RAG (Phase 6).

Builds a per-ticker vector index over the company's filing text (annual report MD&A,
outlook, risk factors, capex, moat, governance), then *retrieves* the passages
relevant to each analyst question and reasons over them. Every claim is grounded in a
retrieved chunk that is attached as evidence.

Offline default uses a hashing embedder + in-memory store (no deps). With
sentence-transformers + ChromaDB installed, the same agent gets semantic retrieval
and persistence via ``build_default_pipeline`` — no changes here.
"""
from __future__ import annotations

from agents.base.agent import AgentContext, BaseAgent
from backend.app.schemas.common import AgentResult, Evidence, Signal, SignalDirection
from rag import RAGPipeline
from services.nlp import score_sentiment
from services.scoring import clamp, mean

# Analyst questions → retrieval queries. Kept explicit so the report is auditable.
_QUESTIONS: dict[str, str] = {
    "guidance": "management guidance outlook revenue growth margin expectation",
    "outlook": "demand environment order pipeline deal wins confidence",
    "risks": "key risk factors currency inflation competition regulatory client concentration",
    "capex": "capital expenditure expansion capacity investment research development",
    "moat": "competitive advantage moat pricing power switching costs differentiation",
    "governance": "corporate governance board independent directors promoter pledge disclosure",
}


class FilingsRAGAgent(BaseAgent):
    name = "filings"
    default_weight = 0.8

    async def analyze(self, ctx: AgentContext) -> AgentResult:
        if not ctx.bundle.filings:
            return AgentResult(
                agent=self.name, score=0.0, confidence=0.2,
                summary="No filings available for retrieval.",
            )

        pipeline = RAGPipeline()  # offline hashing + in-memory index per ticker
        n_chunks = pipeline.ingest(ctx.bundle.filings)
        if n_chunks == 0:
            return AgentResult(
                agent=self.name, score=0.0, confidence=0.2,
                summary="Filings contained no indexable text.",
            )

        retrieved: dict[str, list] = {
            theme: pipeline.query(query, k=2) for theme, query in _QUESTIONS.items()
        }

        tones = {theme: self._tone(chunks) for theme, chunks in retrieved.items()}
        # Guidance/outlook/moat drive the numeric score; risks feed warnings.
        score = clamp(
            0.45 * tones["guidance"] + 0.25 * tones["outlook"] + 0.30 * tones["moat"]
        )

        signals, evidence = self._signals_and_evidence(retrieved, tones)

        guidance_text = self._joined(retrieved["guidance"])
        digest = await ctx.llm.summarize(
            guidance_text, instruction="Summarize management guidance and outlook in one line."
        )
        mood = "optimistic" if score > 0.05 else "cautious" if score < -0.05 else "balanced"
        avg_sim = mean(
            [c.score for chunks in retrieved.values() for c in chunks] or [0.0]
        )
        summary = (
            f"Management tone reads {mood} across {n_chunks} indexed passages. {digest}"
        ).strip()

        return AgentResult(
            agent=self.name,
            score=score,
            confidence=round(min(0.6, 0.3 + 0.05 * len(retrieved)), 3),
            summary=summary,
            signals=signals,
            evidence=evidence,
            metrics={
                "filings_guidance_tone": tones["guidance"],
                "filings_outlook_tone": tones["outlook"],
                "filings_moat_tone": tones["moat"],
                "filings_chunks_indexed": float(n_chunks),
                "filings_retrieval_score": round(avg_sim, 4),
            },
        )

    @staticmethod
    def _joined(chunks: list) -> str:
        return " ".join(c.text for c in chunks)

    @classmethod
    def _tone(cls, chunks: list) -> float:
        return clamp(score_sentiment(cls._joined(chunks))) if chunks else 0.0

    @classmethod
    def _signals_and_evidence(
        cls, retrieved: dict[str, list], tones: dict[str, float]
    ) -> tuple[list[Signal], list[Evidence]]:
        signals: list[Signal] = []
        evidence: list[Evidence] = []

        def add_signal(theme: str, label: str, direction: SignalDirection, weight: float) -> None:
            chunks = retrieved.get(theme) or []
            if not chunks:
                return
            snippet = chunks[0].text
            signals.append(
                Signal(label=label, direction=direction,
                       detail=snippet[:150] + ("…" if len(snippet) > 150 else ""), weight=weight)
            )
            evidence.append(
                Evidence(source=f"filing:{chunks[0].metadata.get('source', theme)}",
                         snippet=snippet[:200])
            )

        g = tones["guidance"]
        add_signal(
            "guidance", "Management guidance",
            SignalDirection.bullish if g > 0.05 else SignalDirection.bearish if g < -0.05
            else SignalDirection.neutral,
            0.8,
        )
        add_signal("moat", "Competitive moat", SignalDirection.bullish, 0.6)
        add_signal("risks", "Disclosed risk factors", SignalDirection.bearish, 0.5)
        add_signal(
            "governance", "Corporate governance",
            SignalDirection.bullish if tones["governance"] >= 0 else SignalDirection.bearish, 0.4,
        )
        return signals, evidence
