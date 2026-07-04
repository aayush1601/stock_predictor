"""OrchestratorAgent — the conductor.

Responsibilities:
1. Fetch the shared data bundle for the ticker.
2. Fan work out to every specialist agent **in parallel**.
3. Fuse results via the Prediction Agent.
4. Attach an explanation via the Explainability Agent.
5. Assemble the final :class:`ResearchReport`.

The pipeline is exposed as discrete **stage methods** (``build_context``,
``run_specialists``, ``predict_stage``, ``explain_stage``, ``assemble_report``) so it
can be driven either directly (``analyze``) or as an explicit node graph
(:mod:`agents.graph`, Phase 8 / LangGraph). Failure of any single specialist is
isolated by ``BaseAgent.run``, so a partial data outage degrades quality rather than
erroring.
"""
from __future__ import annotations

import asyncio

from backend.app.core.config import Settings
from backend.app.core.logging import get_logger
from backend.app.llm.base import LLMClient
from backend.app.schemas.common import AgentResult
from backend.app.schemas.report import Explanation, Prediction, ResearchReport
from models.ml import Predictor, load_predictor
from services.data import MarketDataService

from .base.agent import AgentContext
from .explainability import ExplainabilityAgent
from .prediction import PredictionAgent
from .specialists import SPECIALIST_AGENT_CLASSES

logger = get_logger("agents.orchestrator")

#: Canonical display order for agent results (independent of execution order).
AGENT_ORDER = [
    "financial", "valuation", "technical", "news",
    "filings", "sentiment", "macro", "risk",
]


class OrchestratorAgent:
    """Coordinates specialists → prediction → explanation → report."""

    def __init__(
        self,
        settings: Settings,
        llm: LLMClient,
        *,
        data_service: MarketDataService | None = None,
        predictor: Predictor | None = None,
        use_graph: bool | None = None,
    ) -> None:
        self._settings = settings
        self._llm = llm
        self._data = data_service or MarketDataService(
            yfinance_suffix=settings.yfinance_suffix,
            use_live=settings.data_use_live,
        )
        # Serve the trained artifact if present, else the heuristic baseline.
        self._predictor = predictor or load_predictor(settings.model_artifact_path)
        self.specialists = [cls() for cls in SPECIALIST_AGENT_CLASSES]
        self._prediction_agent = PredictionAgent(self._predictor)
        self._explainer = ExplainabilityAgent(self._predictor)
        self._use_graph = (
            use_graph if use_graph is not None else settings.orchestrator == "graph"
        )

    # ── Stage methods (reused by analyze() and the graph executor) ───────
    async def build_context(
        self, ticker: str, horizon_days: int, market: str
    ) -> AgentContext:
        bundle = await self._data.get_bundle(ticker, market)
        return AgentContext(
            ticker=ticker, horizon_days=horizon_days, market=market,
            bundle=bundle, llm=self._llm,
        )

    async def run_specialists(self, ctx: AgentContext) -> list[AgentResult]:
        results = await asyncio.gather(*(agent.run(ctx) for agent in self.specialists))
        return self.order_results(list(results))

    @staticmethod
    def order_results(results: list[AgentResult]) -> list[AgentResult]:
        return sorted(results, key=lambda r: AGENT_ORDER.index(r.agent)
                      if r.agent in AGENT_ORDER else 99)

    def predict_stage(self, results: list[AgentResult], horizon_days: int):
        return self._prediction_agent.predict(results, horizon_days)

    def explain_stage(
        self, results: list[AgentResult], prediction: Prediction, features: dict[str, float]
    ) -> Explanation:
        return self._explainer.explain(results, prediction, features)

    def assemble_report(
        self, ctx: AgentContext, results: list[AgentResult], prediction: Prediction,
        explanation: Explanation, composite: float, risk_level,
    ) -> ResearchReport:
        return ResearchReport(
            ticker=ctx.ticker,
            company_name=ctx.bundle.company_name,
            market=ctx.market,
            benchmark=self._settings.default_benchmark,
            prediction=prediction,
            explanation=explanation,
            risk_level=risk_level,
            composite_score=composite,
            agent_results=results,
        )

    # ── Entry point ──────────────────────────────────────────────────────
    async def analyze(
        self, ticker: str, horizon_days: int, market: str = "IN"
    ) -> ResearchReport:
        if self._use_graph:
            from .graph import run_analysis_graph  # lazy to avoid import cycle
            return await run_analysis_graph(self, ticker, horizon_days, market)
        return await self._analyze_linear(ticker, horizon_days, market)

    async def _analyze_linear(
        self, ticker: str, horizon_days: int, market: str
    ) -> ResearchReport:
        logger.info("analysis_start", ticker=ticker, horizon=horizon_days, market=market,
                    mode="linear")
        ctx = await self.build_context(ticker, horizon_days, market)
        results = await self.run_specialists(ctx)
        prediction, composite, risk_level, features = self.predict_stage(results, horizon_days)
        explanation = self.explain_stage(results, prediction, features)
        report = self.assemble_report(
            ctx, results, prediction, explanation, composite, risk_level
        )
        logger.info("analysis_complete", ticker=ticker,
                    prob=prediction.outperform_probability, rating=prediction.rating.value,
                    risk=risk_level.value)
        return report
