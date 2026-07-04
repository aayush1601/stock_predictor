"""Select an :class:`LLMClient` from settings.

Only the offline client is implemented in this phase; the hosted providers raise a
clear error until wired up (Phase 8), but the factory shape is final so nothing
else in the codebase changes when they land.
"""
from __future__ import annotations

from ..core.config import LLMProvider, Settings
from .base import LLMClient
from .offline import OfflineLLMClient


def build_llm_client(settings: Settings) -> LLMClient:
    """Return the configured LLM client (defaults to offline)."""
    provider = settings.llm_provider
    if provider == LLMProvider.offline:
        return OfflineLLMClient()

    # Hosted providers are intentionally deferred to a later phase. When enabled,
    # instantiate the matching adapter here (OpenAIClient, AnthropicClient, ...).
    raise NotImplementedError(
        f"LLM provider '{provider.value}' is not wired yet. "
        "Set LLM_PROVIDER=offline to use the free default."
    )
