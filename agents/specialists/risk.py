"""Risk Assessment Agent — flags red-flags and assigns an overall risk level."""
from __future__ import annotations

from agents.base.agent import AgentContext, BaseAgent
from backend.app.schemas.common import AgentResult, RiskLevel, Signal, SignalDirection


class RiskAssessmentAgent(BaseAgent):
    name = "risk"
    default_weight = 1.0

    async def analyze(self, ctx: AgentContext) -> AgentResult:
        f = ctx.bundle.fundamentals
        v = ctx.bundle.valuation
        t = ctx.bundle.technicals
        flags: list[Signal] = []
        risk_points = 0.0

        def flag(label: str, detail: str, weight: float) -> None:
            nonlocal risk_points
            risk_points += weight
            flags.append(
                Signal(label=label, direction=SignalDirection.bearish, detail=detail, weight=weight)
            )

        if f["debt_to_equity"] > 1.2:
            flag("High leverage", f"D/E {f['debt_to_equity']:.2f} above comfort", 1.0)
        if f["interest_coverage"] < 3:
            flag("Weak coverage", f"Interest coverage {f['interest_coverage']:.1f}x", 1.0)
        if f["free_cash_flow_margin"] < 0:
            flag("Negative FCF", "Company is burning cash", 1.0)
        if f["net_profit_growth_yoy"] < 0:
            flag("Declining profit", f"Profit {f['net_profit_growth_yoy']:.0%} YoY", 0.8)
        if v["pe"] > v["sector_pe"] * 1.4:
            flag("Rich valuation", f"PE {v['pe']:.1f} >> sector {v['sector_pe']:.1f}", 0.7)
        if t["rsi_14"] > 75:
            flag("Overbought", f"RSI {t['rsi_14']:.0f}", 0.5)
        if t["atr_pct"] > 0.045:
            flag("High volatility", f"ATR {t['atr_pct']:.1%} of price", 0.5)
        if f["promoter_holding"] < 0.30:
            flag("Low promoter stake", f"Promoter holding {f['promoter_holding']:.0%}", 0.4)

        if risk_points >= 3.0:
            level = RiskLevel.high
        elif risk_points >= 1.2:
            level = RiskLevel.medium
        else:
            level = RiskLevel.low

        # Risk maps to a (negative-leaning) score so it can join the composite.
        score = max(-1.0, -risk_points / 4.0)
        summary = (
            f"Risk level: {level.value} ({len(flags)} flag(s)). "
            + ("; ".join(fl.label for fl in flags) if flags else "No material red flags detected.")
        )
        return AgentResult(
            agent=self.name,
            score=score,
            confidence=0.6,
            summary=summary,
            signals=flags,
            metrics={"risk_points": risk_points, "risk_flag_count": float(len(flags))},
            warnings=[fl.label for fl in flags],
        )
