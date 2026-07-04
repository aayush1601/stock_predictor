"""Application settings, loaded from environment / .env (12-factor).

All configuration flows through a single cached :class:`Settings` instance so that
agents, services and the API share one source of truth. Sensible offline-first
defaults mean the platform runs with zero configuration.
"""
from __future__ import annotations

from enum import Enum
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppEnv(str, Enum):
    development = "development"
    production = "production"
    test = "test"


class LLMProvider(str, Enum):
    offline = "offline"
    openai = "openai"
    anthropic = "anthropic"
    gemini = "gemini"


class CacheBackend(str, Enum):
    memory = "memory"
    redis = "redis"


class Settings(BaseSettings):
    """Typed, validated application configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Core
    app_env: AppEnv = AppEnv.development
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"
    project_name: str = "Agentic AI Equity Research Platform"

    # Market defaults (Indian market)
    default_market: str = "IN"
    default_benchmark: str = "^NSEI"           # NIFTY 50 on yfinance
    yfinance_suffix: str = ".NS"               # NSE suffix
    supported_horizons: tuple[int, ...] = (30, 60, 90)
    data_use_live: bool = True                 # try live yfinance before synthetic
    orchestrator: str = "linear"               # "linear" or "graph" (see agents.graph)

    # LLM (pluggable, offline by default)
    llm_provider: LLMProvider = LLMProvider.offline
    llm_model: str = "heuristic"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None

    # Optional paid data providers
    fmp_api_key: str | None = None
    alphavantage_api_key: str | None = None
    finnhub_api_key: str | None = None
    fred_api_key: str | None = None

    # Cache
    cache_backend: CacheBackend = CacheBackend.memory
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 900

    # Rate limiting
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 60

    # ML model artifact (trained in Phase 7; None/absent → heuristic baseline)
    model_artifact_path: str | None = "models/artifacts/model.json"

    # Persistence / RAG (optional in early phases)
    database_url: str | None = None
    chroma_dir: str = "rag/store/chroma"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # CORS
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    @property
    def is_production(self) -> bool:
        return self.app_env == AppEnv.production


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide cached settings instance."""
    return Settings()
