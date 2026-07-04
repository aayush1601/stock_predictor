"""Valuation Agent — multiples vs sector, DCF upside, margin of safety."""
from __future__ import annotations

from agents.base.agent import AgentContext, BaseAgent
from backend.app.schemas.common import AgentResult, Signal, SignalDirection
from services.scoring import band_score, higher_better, lower_better, mean


class ValuationAgent(BaseAgent):
    name = "valuation"
    default_weight = 1.2

    async def analyze(self, ctx: AgentContext) -> AgentResult:
        v = ctx.bundle.valuation
        pe_vs_sector = (v["sector_pe"] - v["pe"]) / v["sector_pe"]  # +ve = cheaper

        components = {
            "pe_vs_sector": band_score(pe_vs_sector, -0.5, 0.5),
            "peg": lower_better(v["peg"], 0.8, 2.5),
            "ev_ebitda": lower_better(v["ev_ebitda"], 8.0, 22.0),
            "dcf_upside": higher_better(v["dcf_upside"], -0.20, 0.25),
            "margin_of_safety": higher_better(v["margin_of_safety"], -0.20, 0.25),
        }
        score = mean(components.values())

        cheap = v["pe"] < v["sector_pe"]
        signals = [
            Signal(
                label="PE vs sector",
                direction=SignalDirection.bullish if cheap else SignalDirection.bearish,
                detail=(
                    f"PE {v['pe']:.1f} vs sector {v['sector_pe']:.1f} — "
                    f"{'discount' if cheap else 'premium'}"
                ),
                weight=abs(components["pe_vs_sector"]) + 0.1,
            ),
            Signal(
                label="DCF upside",
                direction=(
                    SignalDirection.bullish if v["dcf_upside"] > 0 else SignalDirection.bearish
                ),
                detail=f"DCF implies {v['dcf_upside']:+.0%} vs current price",
                weight=abs(components["dcf_upside"]) + 0.1,
            ),
            Signal(
                label="PEG",
                direction=(
                    SignalDirection.bullish if v["peg"] < 1.5 else SignalDirection.bearish
                ),
                detail=f"PEG {v['peg']:.2f}",
                weight=abs(components["peg"]) + 0.1,
            ),
        ]

        verdict = (
            "undervalued" if score > 0.25 else "expensive" if score < -0.25 else "fairly valued"
        )
        summary = (
            f"On a blended basis the stock looks {verdict}: PE {v['pe']:.1f} "
            f"(sector {v['sector_pe']:.1f}), EV/EBITDA {v['ev_ebitda']:.1f}, "
            f"DCF upside {v['dcf_upside']:+.0%}, margin of safety {v['margin_of_safety']:+.0%}."
        )
        return AgentResult(
            agent=self.name,
            score=score,
            confidence=0.5 if ctx.bundle.is_synthetic else 0.75,
            summary=summary,
            signals=signals,
            metrics={f"val_{k}": val for k, val in components.items()},
        )
