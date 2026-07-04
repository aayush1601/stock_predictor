"""FastAPI dependency providers (composition root).

Wires settings → LLM client → cache → orchestrator. Singletons are cached so the
LLM/model are constructed once per process; the orchestrator is cheap to build and
created per request to stay stateless.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from agents.orchestrator import OrchestratorAgent
from backend.app.core.cache import Cache, build_cache
from backend.app.core.config import Settings, get_settings
from backend.app.llm.base import LLMClient
from backend.app.llm.factory import build_llm_client


@lru_cache
def get_llm_client_cached() -> LLMClient:
    return build_llm_client(get_settings())


@lru_cache
def get_cache_cached() -> Cache:
    s = get_settings()
    return build_cache(s.cache_backend.value, s.redis_url, s.cache_ttl_seconds)


def get_settings_dep() -> Settings:
    return get_settings()


def get_llm_dep() -> LLMClient:
    return get_llm_client_cached()


def get_cache_dep() -> Cache:
    return get_cache_cached()


def get_orchestrator(
    settings: Annotated[Settings, Depends(get_settings_dep)],
    llm: Annotated[LLMClient, Depends(get_llm_dep)],
) -> OrchestratorAgent:
    return OrchestratorAgent(settings, llm)


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]
LLMDep = Annotated[LLMClient, Depends(get_llm_dep)]
CacheDep = Annotated[Cache, Depends(get_cache_dep)]
OrchestratorDep = Annotated[OrchestratorAgent, Depends(get_orchestrator)]
