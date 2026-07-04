"""Macroeconomic Agent — does the macro backdrop support the stock?"""
from __future__ import annotations

from agents.base.agent import AgentContext, BaseAgent
from backend.app.schemas.common import AgentResult, Signal, SignalDirection
from services.scoring import band_score, higher_better, lower_better, mean


class MacroeconomicAgent(BaseAgent):
    name = "macro"
    default_weight = 0.7

    async def analyze(self, ctx: AgentContext) -> AgentResult:
        m = ctx.bundle.macro
        components = {
            "inflation": lower_better(m["cpi_inflation"], 0.03, 0.07),
            "growth": higher_better(m["gdp_growth"], 0.05, 0.08),
            "fii_flow": band_score(m["fii_flow_z"], -1.5, 1.5),
            "sector_momentum": band_score(m["sector_momentum"], -0.15, 0.20),
            "currency": band_score(-m["usd_inr_trend"], -0.04, 0.04),  # INR strength = +ve
        }
        score = mean(components.values())
        signals = [
            Signal(
                label="Inflation",
                direction=(
                    SignalDirection.bearish if m["cpi_inflation"] > 0.06
                    else SignalDirection.bullish
                ),
                detail=f"CPI at {m['cpi_inflation']:.1%} (repo {m['repo_rate']:.1%})",
                weight=0.5,
            ),
            Signal(
                label="FII flows",
                direction=(
                    SignalDirection.bullish if m["fii_flow_z"] > 0 else SignalDirection.bearish
                ),
                detail=f"FII flow z-score {m['fii_flow_z']:+.1f}",
                weight=0.5,
            ),
            Signal(
                label="Sector momentum",
                direction=(
                    SignalDirection.bullish if m["sector_momentum"] > 0
                    else SignalDirection.bearish
                ),
                detail=f"Sector {m['sector_momentum']:+.0%} recent",
                weight=0.4,
            ),
        ]
        backdrop = (
            "supportive" if score > 0.2 else "headwind" if score < -0.2 else "neutral"
        )
        summary = (
            f"Macro backdrop is {backdrop}: GDP {m['gdp_growth']:.1%}, CPI "
            f"{m['cpi_inflation']:.1%}, FII flow z {m['fii_flow_z']:+.1f}."
        )
        return AgentResult(
            agent=self.name,
            score=score,
            confidence=0.5,
            summary=summary,
            signals=signals,
            metrics={f"macro_{k}": v for k, v in components.items()},
        )
