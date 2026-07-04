"""Offline, dependency-free LLM client.

Provides deterministic, explainable text so the whole platform runs with no API
keys and no network. It does lightweight extractive summarization (lead sentences +
keyword scoring) rather than pretending to be a generative model. Swap in a real
provider via ``LLM_PROVIDER`` when you have a key.
"""
from __future__ import annotations

import re

from .base import LLMClient, LLMMessage, LLMResponse

_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
# Finance-salient cue words used to rank sentences for the extractive summary.
_CUE_WORDS = {
    "growth", "revenue", "profit", "margin", "guidance", "order", "expansion",
    "debt", "risk", "acquisition", "partnership", "demand", "capex", "dividend",
    "outlook", "record", "decline", "loss", "downgrade", "upgrade",
}


class OfflineLLMClient(LLMClient):
    """Deterministic extractive summarizer. Never calls the network."""

    provider = "offline"
    model = "heuristic-extractive"

    async def complete(
        self, messages: list[LLMMessage], *, temperature: float = 0.2, max_tokens: int = 512
    ) -> LLMResponse:
        user_text = "\n".join(m.content for m in messages if m.role == "user")
        summary = self._extractive_summary(user_text, max_sentences=3)
        return LLMResponse(text=summary, provider=self.provider, model=self.model)

    @staticmethod
    def _extractive_summary(text: str, *, max_sentences: int = 3) -> str:
        text = text.strip()
        if not text:
            return ""
        sentences = [s.strip() for s in _SENTENCE_RE.split(text) if s.strip()]
        if len(sentences) <= max_sentences:
            return " ".join(sentences)

        def score(idx_sentence: tuple[int, str]) -> float:
            idx, sentence = idx_sentence
            words = re.findall(r"[a-zA-Z]+", sentence.lower())
            cue = sum(1 for w in words if w in _CUE_WORDS)
            position_bonus = 1.0 if idx == 0 else 0.0  # lead sentence matters
            return cue + position_bonus

        ranked = sorted(enumerate(sentences), key=score, reverse=True)
        chosen = sorted(ranked[:max_sentences], key=lambda x: x[0])  # keep order
        return " ".join(s for _, s in chosen)
