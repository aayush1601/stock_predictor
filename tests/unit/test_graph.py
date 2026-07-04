"""Tests for Phase 8 graph orchestration and Phase 9 explainability seam."""
import pytest

from agents.graph import SimpleGraph, build_analysis_graph
from agents.orchestrator import OrchestratorAgent
from backend.app.core.config import Settings
from backend.app.llm.offline import OfflineLLMClient
from models.ml import HeuristicEnsemble, LinearModelPredictor, explain_prediction
from models.ml.features import AGENT_FEATURES


# ── SimpleGraph executor ─────────────────────────────────────────────────
async def test_simple_graph_runs_in_dependency_order():
    g = SimpleGraph()
    order: list[str] = []

    async def a(_s):
        order.append("a")
        return {"a": 1}

    async def b(_s):
        order.append("b")
        return {"b": 2}

    async def c(s):
        order.append("c")
        return {"sum": s["a"] + s["b"]}

    g.add_node("a", a)
    g.add_node("b", b)
    g.add_node("c", c)
    g.add_edge("a", "c")
    g.add_edge("b", "c")
    state = await g.run({})
    assert state["sum"] == 3
    assert order.index("c") > order.index("a")
    assert order.index("c") > order.index("b")


def test_simple_graph_detects_cycle():
    g = SimpleGraph()
    g.add_node("x", None)
    g.add_node("y", None)
    g.add_edge("x", "y")
    g.add_edge("y", "x")
    with pytest.raises(ValueError):
        g._levels()


def test_graph_has_fanout_fanin_structure():
    orch = OrchestratorAgent(Settings(), OfflineLLMClient())
    g = build_analysis_graph(orch)
    levels = g._levels()
    assert levels[0] == ["fetch_data"]                # single entry
    specialist_level = levels[1]
    assert len(specialist_level) == 8                 # all specialists parallel
    assert levels[-1] == ["assemble"]                 # single exit


# ── Graph vs linear equivalence ──────────────────────────────────────────
async def test_graph_and_linear_produce_same_report():
    pred = HeuristicEnsemble()
    linear = OrchestratorAgent(Settings(orchestrator="linear"), OfflineLLMClient(),
                               predictor=pred)
    graph = OrchestratorAgent(Settings(orchestrator="graph"), OfflineLLMClient(),
                              predictor=pred)
    r1 = await linear.analyze("TCS", 30, "IN")
    r2 = await graph.analyze("TCS", 30, "IN")
    assert r1.prediction.outperform_probability == r2.prediction.outperform_probability
    assert [a.agent for a in r1.agent_results] == [a.agent for a in r2.agent_results]
    assert r1.composite_score == r2.composite_score


# ── Phase 9 explainability seam ──────────────────────────────────────────
def _feats(**kw):
    base = {f: 0.0 for f in AGENT_FEATURES}
    base.update(kw)
    return base


def test_explain_uses_exact_for_linear():
    weights = {f: 0.0 for f in AGENT_FEATURES} | {"financial_score": 2.0}
    p = LinearModelPredictor(weights=weights, intercept=0.0,
                             mean={f: 0.0 for f in AGENT_FEATURES},
                             std={f: 1.0 for f in AGENT_FEATURES})
    out = explain_prediction(p, _feats(financial_score=0.8))
    # Exact linear attribution puts all weight on the only active feature.
    assert out["financial_score"] == pytest.approx(1.0, abs=1e-6)


def test_occlusion_fallback_for_predictor_without_importances():
    class BareLinear:
        name = "bare"
        def predict_proba(self, feats):
            z = 2.0 * feats.get("financial_score", 0.0) - 2.0 * feats.get("risk_score", 0.0)
            return 1 / (1 + pow(2.718281828, -z))

    out = explain_prediction(BareLinear(), _feats(financial_score=0.6, risk_score=0.4),
                             method="occlusion")
    assert pytest.approx(sum(abs(v) for v in out.values()), rel=1e-3) == 1.0
    # Financial (positive) and risk (negative) should have opposite-signed effects.
    assert out["financial_score"] > 0 and out["risk_score"] < 0
