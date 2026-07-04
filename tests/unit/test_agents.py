"""Unit tests for agents and the orchestrator (offline / synthetic data)."""
import pytest

from agents.orchestrator import OrchestratorAgent
from backend.app.core.config import get_settings
from backend.app.llm.offline import OfflineLLMClient
from backend.app.schemas.common import AgentResult
from backend.app.schemas.report import ResearchReport
from models.ml import HeuristicEnsemble


@pytest.fixture
def orchestrator() -> OrchestratorAgent:
    return OrchestratorAgent(get_settings(), OfflineLLMClient())


async def test_orchestrator_returns_report(orchestrator: OrchestratorAgent):
    report = await orchestrator.analyze("TCS", 30, "IN")
    assert isinstance(report, ResearchReport)
    assert report.ticker == "TCS"
    assert 0.0 <= report.prediction.outperform_probability <= 1.0
    assert report.explanation.top_reasons, "prediction must always be explained"
    assert len(report.agent_results) == 8


async def test_prediction_is_deterministic(orchestrator: OrchestratorAgent):
    r1 = await orchestrator.analyze("RELIANCE", 60, "IN")
    r2 = await orchestrator.analyze("RELIANCE", 60, "IN")
    assert (
        r1.prediction.outperform_probability == r2.prediction.outperform_probability
    ), "same inputs must yield same prediction (never random)"


async def test_all_agent_results_are_valid(orchestrator: OrchestratorAgent):
    report = await orchestrator.analyze("INFY", 90, "IN")
    for r in report.agent_results:
        assert isinstance(r, AgentResult)
        assert -1.0 <= r.score <= 1.0
        assert 0.0 <= r.confidence <= 1.0
        assert r.summary


def test_heuristic_ensemble_probability_and_importances():
    model = HeuristicEnsemble()
    bullish = {f"{a}_score": 0.8 for a in ["financial", "valuation", "technical", "news",
                                           "filings", "sentiment", "macro", "risk"]}
    bearish = {k: -0.8 for k in bullish}
    assert model.predict_proba(bullish) > 0.6
    assert model.predict_proba(bearish) < 0.4
    imp = model.feature_importances(bullish)
    assert pytest.approx(sum(abs(v) for v in imp.values()), rel=1e-3) == 1.0
