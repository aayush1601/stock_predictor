"""LLM provider abstraction.

Agents depend on this interface, never on a concrete SDK. That keeps the platform
free/offline by default while allowing a drop-in upgrade to OpenAI/Anthropic/Gemini
by changing one env var. All methods are async.
"""
from __future__ import annotations

import abc
from dataclasses import dataclass


@dataclass(slots=True)
class LLMMessage:
    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass(slots=True)
class LLMResponse:
    text: str
    provider: str
    model: str
    tokens: int | None = None


class LLMClient(abc.ABC):
    """Abstract async LLM client used for summarization / reasoning over text."""

    provider: str = "base"
    model: str = "base"

    @abc.abstractmethod
    async def complete(
        self, messages: list[LLMMessage], *, temperature: float = 0.2, max_tokens: int = 512
    ) -> LLMResponse:
        """Return a completion for a chat-style message list."""

    async def summarize(self, text: str, *, instruction: str = "Summarize concisely.") -> str:
        """Convenience helper used by the news / filings agents."""
        resp = await self.complete(
            [
                LLMMessage(role="system", content=instruction),
                LLMMessage(role="user", content=text),
            ]
        )
        return resp.text
