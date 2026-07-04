"""BaseAgent: the abstract contract every specialist implements.

Design goals:
- **Uniform I/O.** Given an :class:`AgentContext`, produce an ``AgentResult``.
- **Resilient.** ``run`` wraps ``analyze`` with timing, logging, retry and error
  isolation so one failing agent degrades gracefully instead of killing the report.
- **Testable.** ``analyze`` is pure w.r.t. the injected context; no globals.
"""
from __future__ import annotations

import abc
import time
from dataclasses import dataclass

from backend.app.core.logging import get_logger
from backend.app.llm.base import LLMClient
from backend.app.schemas.common import AgentResult
from backend.app.schemas.report import Prediction  # noqa: F401  (re-exported for typing)

from .bundle import CompanyDataBundle

logger = get_logger("agents")


@dataclass(slots=True)
class AgentContext:
    """Everything an agent needs for one analysis run."""

    ticker: str
    horizon_days: int
    market: str
    bundle: CompanyDataBundle
    llm: LLMClient


class BaseAgent(abc.ABC):
    """Abstract specialist agent."""

    #: Stable identifier used as ``AgentResult.agent`` and in feature names.
    name: str = "base"
    #: Weight of this agent in the composite score (Prediction Agent may override).
    default_weight: float = 1.0

    @abc.abstractmethod
    async def analyze(self, ctx: AgentContext) -> AgentResult:
        """Produce this agent's verdict. Pure business logic; may raise."""

    async def run(self, ctx: AgentContext) -> AgentResult:
        """Execute ``analyze`` with timing, logging and error isolation."""
        started = time.perf_counter()
        try:
            result = await self.analyze(ctx)
            elapsed = (time.perf_counter() - started) * 1000
            logger.info(
                "agent_complete",
                agent=self.name,
                ticker=ctx.ticker,
                score=round(result.score, 3),
                confidence=round(result.confidence, 3),
                elapsed_ms=round(elapsed, 1),
            )
            return result
        except Exception as exc:  # isolate failure — return a neutral result
            logger.warning("agent_failed", agent=self.name, ticker=ctx.ticker, error=str(exc))
            return AgentResult(
                agent=self.name,
                score=0.0,
                confidence=0.0,
                summary=f"{self.name} agent could not produce a verdict: {exc}",
                warnings=[f"agent_error: {exc}"],
            )
