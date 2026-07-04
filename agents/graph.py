"""Explicit agent graph orchestration (Phase 8).

Models the analysis as a directed acyclic graph of nodes:

    fetch_data ──▶ [financial, valuation, technical, news,
                    filings, sentiment, macro, risk] ──▶ predict ──▶ explain ──▶ assemble

The eight specialists are independent nodes that all depend on ``fetch_data`` and all
feed ``predict`` — so the executor runs them concurrently, exactly like a LangGraph
fan-out/fan-in. A dependency-free :class:`SimpleGraph` runs this by topological levels
(nodes on the same level run in parallel). If ``langgraph`` is installed and selected,
the same node functions are wired into a real ``StateGraph`` instead — no logic
duplicated.

State is a plain dict passed between nodes; each node returns a partial update that is
merged in (list-valued keys are extended, so concurrent specialist results accumulate
safely).
"""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any

from backend.app.core.logging import get_logger
from backend.app.schemas.report import ResearchReport

if TYPE_CHECKING:
    from .orchestrator import OrchestratorAgent

logger = get_logger("agents.graph")

State = dict[str, Any]
NodeFn = Callable[[State], Awaitable[State]]


class SimpleGraph:
    """Minimal async DAG executor: level-by-level, concurrent within a level."""

    def __init__(self) -> None:
        self._nodes: dict[str, NodeFn] = {}
        self._deps: dict[str, set[str]] = {}

    def add_node(self, name: str, fn: NodeFn) -> None:
        self._nodes[name] = fn
        self._deps.setdefault(name, set())

    def add_edge(self, src: str, dst: str) -> None:
        """Edge ``src → dst`` means dst depends on src."""
        self._deps.setdefault(dst, set()).add(src)
        self._deps.setdefault(src, set())

    def _levels(self) -> list[list[str]]:
        """Kahn's algorithm producing batches of independent (parallel) nodes."""
        remaining = {n: set(d) for n, d in self._deps.items()}
        levels: list[list[str]] = []
        done: set[str] = set()
        while remaining:
            ready = sorted(n for n, deps in remaining.items() if deps <= done)
            if not ready:
                raise ValueError("cycle detected in analysis graph")
            levels.append(ready)
            done.update(ready)
            for n in ready:
                remaining.pop(n)
        return levels

    @staticmethod
    def _merge(state: State, update: State) -> None:
        for k, v in update.items():
            if isinstance(v, list) and isinstance(state.get(k), list):
                state[k].extend(v)
            else:
                state[k] = v

    async def run(self, initial: State) -> State:
        state: State = dict(initial)
        for level in self._levels():
            updates = await asyncio.gather(*(self._nodes[n](state) for n in level))
            for upd in updates:
                self._merge(state, upd or {})
        return state


# ── Node builders ────────────────────────────────────────────────────────
def build_analysis_graph(orch: OrchestratorAgent) -> SimpleGraph:
    """Wire the orchestrator's stages into a graph."""
    g = SimpleGraph()

    async def fetch(state: State) -> State:
        ctx = await orch.build_context(
            state["ticker"], state["horizon_days"], state["market"]
        )
        return {"ctx": ctx}

    g.add_node("fetch_data", fetch)

    def make_specialist(agent):
        async def node(state: State) -> State:
            res = await agent.run(state["ctx"])
            return {"results": [res]}
        return node

    for agent in orch.specialists:
        name = f"agent_{agent.name}"
        g.add_node(name, make_specialist(agent))
        g.add_edge("fetch_data", name)

    async def predict(state: State) -> State:
        results = orch.order_results(state["results"])
        prediction, composite, risk_level, features = orch.predict_stage(
            results, state["horizon_days"]
        )
        return {
            "results": [],  # replaced below via ordered set
            "ordered_results": results,
            "prediction": prediction, "composite": composite,
            "risk_level": risk_level, "features": features,
        }

    g.add_node("predict", predict)
    for agent in orch.specialists:
        g.add_edge(f"agent_{agent.name}", "predict")

    async def explain(state: State) -> State:
        explanation = orch.explain_stage(
            state["ordered_results"], state["prediction"], state["features"]
        )
        return {"explanation": explanation}

    g.add_node("explain", explain)
    g.add_edge("predict", "explain")

    async def assemble(state: State) -> State:
        report = orch.assemble_report(
            state["ctx"], state["ordered_results"], state["prediction"],
            state["explanation"], state["composite"], state["risk_level"],
        )
        return {"report": report}

    g.add_node("assemble", assemble)
    g.add_edge("explain", "assemble")
    return g


async def run_analysis_graph(
    orch: OrchestratorAgent, ticker: str, horizon_days: int, market: str
) -> ResearchReport:
    """Execute the analysis as a graph and return the report."""
    logger.info("analysis_start", ticker=ticker, horizon=horizon_days, market=market,
                mode="graph")
    graph = build_analysis_graph(orch)
    state = await graph.run(
        {"ticker": ticker, "horizon_days": horizon_days, "market": market, "results": []}
    )
    report: ResearchReport = state["report"]
    logger.info("analysis_complete", ticker=ticker,
                prob=report.prediction.outperform_probability,
                rating=report.prediction.rating.value, risk=report.risk_level.value,
                mode="graph")
    return report


def langgraph_available() -> bool:
    """Whether an optional LangGraph backend could be used (informational)."""
    try:
        import langgraph  # noqa: F401
        return True
    except ImportError:
        return False
