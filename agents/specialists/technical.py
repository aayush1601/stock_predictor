"""Technical Analysis Agent — trend, momentum, positioning."""
from __future__ import annotations

from agents.base.agent import AgentContext, BaseAgent
from backend.app.schemas.common import AgentResult, Signal, SignalDirection
from services.scoring import band_score, higher_better, mean


class TechnicalAnalysisAgent(BaseAgent):
    name = "technical"
    default_weight = 1.0

    async def analyze(self, ctx: AgentContext) -> AgentResult:
        t = ctx.bundle.technicals
        golden_cross = t["sma_50"] >= t["sma_200"]
        above_200 = t["price"] >= t["sma_200"]

        # RSI: reward the 45-65 "healthy momentum" band, penalize overbought/oversold.
        rsi = t["rsi_14"]
        rsi_score = 1 - abs(rsi - 55) / 30  # peak at 55
        rsi_score = max(-1.0, min(1.0, rsi_score))

        components = {
            "trend": 0.6 if golden_cross else -0.6,
            "above_200dma": 0.5 if above_200 else -0.5,
            "rsi": rsi_score,
            "macd": band_score(t["macd_hist"], -10, 10),
            "adx_strength": higher_better(t["adx_14"], 15, 35) * (1 if golden_cross else -1),
            "momentum_3m": band_score(t["return_3m"], -0.15, 0.20),
            "volume_trend": band_score(t["volume_trend"], -0.20, 0.30),
        }
        score = mean(components.values())

        signals = [
            Signal(
                label="Golden/Death cross",
                direction=(
                    SignalDirection.bullish if golden_cross else SignalDirection.bearish
                ),
                detail=(
                    "50-DMA above 200-DMA (golden cross)"
                    if golden_cross
                    else "50-DMA below 200-DMA (death cross)"
                ),
                weight=0.8,
            ),
            Signal(
                label="RSI(14)",
                direction=(
                    SignalDirection.bearish
                    if rsi > 70 or rsi < 30
                    else SignalDirection.bullish
                ),
                detail=f"RSI at {rsi:.0f}"
                + (" (overbought)" if rsi > 70 else " (oversold)" if rsi < 30 else ""),
                weight=0.5,
            ),
            Signal(
                label="3M momentum",
                direction=(
                    SignalDirection.bullish if t["return_3m"] > 0 else SignalDirection.bearish
                ),
                detail=f"{t['return_3m']:+.0%} over 3 months",
                weight=0.5,
            ),
        ]
        trend_word = "uptrend" if score > 0.2 else "downtrend" if score < -0.2 else "range-bound"
        summary = (
            f"Price action is {trend_word}: {'golden' if golden_cross else 'death'} cross, "
            f"RSI {rsi:.0f}, ADX {t['adx_14']:.0f}, "
            f"{t['pct_from_52w_high']:+.0%} from 52-week high."
        )
        return AgentResult(
            agent=self.name,
            score=score,
            confidence=0.55 if ctx.bundle.is_synthetic else 0.7,
            summary=summary,
            signals=signals,
            metrics={f"tech_{k}": v for k, v in components.items()},
        )
