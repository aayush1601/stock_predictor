"""OrchestratorAgent — the conductor.

Responsibilities:
1. Fetch the shared data bundle for the ticker.
2. Fan work out to every specialist agent **in parallel** (asyncio).
3. Fuse results via the Prediction Agent.
4. Attach an explanation via the Explainability Agent.
5. Assemble the final :class:`ResearchReport`.

Failure of any single specialist is isolated by ``BaseAgent.run`` (it returns a
neutral result), so a partial data outage degrades quality rather than erroring.
"""
from __future__ import annotations

import asyncio

from backend.app.core.config import Settings
from backend.app.core.logging import get_logger
from backend.app.llm.base import LLMClient
from backend.app.schemas.common import AgentResult
from backend.app.schemas.report import ResearchReport
from models.ml import HeuristicEnsemble, Predictor
from services.data import MarketDataService

from .base.agent import AgentContext
from .explainability import ExplainabilityAgent
from .prediction import PredictionAgent
from .specialists import SPECIALIST_AGENT_CLASSES

logger = get_logger("agents.orchestrator")


class OrchestratorAgent:
    """Coordinates specialists → prediction → explanation → report."""

    def __init__(
        self,
        settings: Settings,
        llm: LLMClient,
        *,
        data_service: MarketDataService | None = None,
        predictor: Predictor | None = None,
    ) -> None:
        self._settings = settings
        self._llm = llm
        self._data = data_service or MarketDataService(
            yfinance_suffix=settings.yfinance_suffix
        )
        self._predictor = predictor or HeuristicEnsemble()
        self._specialists = [cls() for cls in SPECIALIST_AGENT_CLASSES]
        self._prediction_agent = PredictionAgent(self._predictor)
        self._explainer = ExplainabilityAgent(self._predictor)

    async def analyze(
        self, ticker: str, horizon_days: int, market: str = "IN"
    ) -> ResearchReport:
        logger.info("analysis_start", ticker=ticker, horizon=horizon_days, market=market)

        bundle = await self._data.get_bundle(ticker, market)
        ctx = AgentContext(
            ticker=ticker,
            horizon_days=horizon_days,
            market=market,
            bundle=bundle,
            llm=self._llm,
        )

        # Run all specialists concurrently.
        results: list[AgentResult] = await asyncio.gather(
            *(agent.run(ctx) for agent in self._specialists)
        )

        prediction, composite, risk_level, features = self._prediction_agent.predict(
            results, horizon_days
        )
        explanation = self._explainer.explain(results, prediction, features)

        report = ResearchReport(
            ticker=ticker,
            company_name=bundle.company_name,
            market=market,
            benchmark=self._settings.default_benchmark,
            prediction=prediction,
            explanation=explanation,
            risk_level=risk_level,
            composite_score=composite,
            agent_results=results,
        )
        logger.info(
            "analysis_complete",
            ticker=ticker,
            prob=prediction.outperform_probability,
            rating=prediction.rating.value,
            risk=risk_level.value,
        )
        return report
