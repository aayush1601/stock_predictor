"""Financial Statement Agent — profitability, growth, leverage, liquidity."""
from __future__ import annotations

from agents.base.agent import AgentContext, BaseAgent
from backend.app.schemas.common import (
    AgentResult,
    Signal,
    SignalDirection,
)
from services.scoring import higher_better, lower_better, mean


class FinancialStatementAgent(BaseAgent):
    name = "financial"
    default_weight = 1.4

    async def analyze(self, ctx: AgentContext) -> AgentResult:
        f = ctx.bundle.fundamentals
        signals: list[Signal] = []

        components: dict[str, float] = {
            "revenue_growth": higher_better(f["revenue_growth_yoy"], -0.05, 0.20),
            "profit_growth": higher_better(f["net_profit_growth_yoy"], -0.10, 0.25),
            "roe": higher_better(f["roe"], 0.08, 0.25),
            "roce": higher_better(f["roce"], 0.10, 0.25),
            "operating_margin": higher_better(f["operating_margin"], 0.08, 0.25),
            "debt_to_equity": lower_better(f["debt_to_equity"], 0.0, 1.5),
            "interest_coverage": higher_better(f["interest_coverage"], 2.0, 10.0),
            "current_ratio": higher_better(f["current_ratio"], 1.0, 2.0),
            "fcf_margin": higher_better(f["free_cash_flow_margin"], 0.0, 0.15),
        }
        score = mean(components.values())

        def add(label: str, key: str, good_msg: str, bad_msg: str) -> None:
            c = components[key]
            direction = (
                SignalDirection.bullish
                if c > 0.15
                else SignalDirection.bearish
                if c < -0.15
                else SignalDirection.neutral
            )
            signals.append(
                Signal(
                    label=label,
                    direction=direction,
                    detail=good_msg if c >= 0 else bad_msg,
                    weight=abs(c) + 0.1,
                )
            )

        add("ROE", "roe", f"Healthy ROE at {f['roe']:.0%}", f"Weak ROE at {f['roe']:.0%}")
        add(
            "Revenue growth", "revenue_growth",
            f"Top line growing {f['revenue_growth_yoy']:.0%} YoY",
            f"Sluggish revenue {f['revenue_growth_yoy']:.0%} YoY",
        )
        add(
            "Leverage", "debt_to_equity",
            f"Comfortable D/E of {f['debt_to_equity']:.2f}",
            f"Elevated D/E of {f['debt_to_equity']:.2f}",
        )
        add(
            "Cash generation", "fcf_margin",
            f"Positive FCF margin {f['free_cash_flow_margin']:.0%}",
            f"Thin/negative FCF margin {f['free_cash_flow_margin']:.0%}",
        )

        verdict = (
            "fundamentally strong" if score > 0.25
            else "fundamentally weak" if score < -0.25
            else "mixed fundamentals"
        )
        summary = (
            f"{ctx.bundle.company_name} shows {verdict}: ROE {f['roe']:.0%}, "
            f"revenue growth {f['revenue_growth_yoy']:.0%}, D/E {f['debt_to_equity']:.2f}, "
            f"FCF margin {f['free_cash_flow_margin']:.0%}."
        )
        confidence = 0.5 if ctx.bundle.is_synthetic else 0.8

        return AgentResult(
            agent=self.name,
            score=score,
            confidence=confidence,
            summary=summary,
            signals=signals,
            metrics={f"fin_{k}": v for k, v in components.items()},
        )
