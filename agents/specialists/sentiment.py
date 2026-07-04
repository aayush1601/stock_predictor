"""Social Sentiment Agent — retail/community positioning (X, Reddit, StockTwits)."""
from __future__ import annotations

from agents.base.agent import AgentContext, BaseAgent
from backend.app.schemas.common import AgentResult, Signal, SignalDirection
from services.scoring import band_score, clamp, mean


class SocialSentimentAgent(BaseAgent):
    name = "sentiment"
    default_weight = 0.6

    async def analyze(self, ctx: AgentContext) -> AgentResult:
        soc = ctx.bundle.social
        bullish = soc["bullish_ratio"]
        volume_z = soc["message_volume_z"]

        components = {
            "bullish_ratio": band_score(bullish, 0.35, 0.65),
            # High chatter amplifies the crowd's tilt (can cut both ways).
            "volume_tilt": clamp(band_score(bullish, 0.35, 0.65) * (0.5 + max(volume_z, 0) / 4)),
        }
        score = mean(components.values())
        direction = (
            SignalDirection.bullish if bullish > 0.55
            else SignalDirection.bearish if bullish < 0.45
            else SignalDirection.neutral
        )
        signals = [
            Signal(
                label="Community tilt",
                direction=direction,
                detail=f"{bullish:.0%} of discussion is bullish",
                weight=0.6,
            ),
            Signal(
                label="Chatter volume",
                direction=SignalDirection.neutral,
                detail=f"Message volume z-score {volume_z:+.1f}",
                weight=0.3,
            ),
        ]
        tilt = "bullish" if bullish > 0.55 else "bearish" if bullish < 0.45 else "split"
        chatter = "elevated" if volume_z > 1 else "normal"
        summary = f"Retail community is {tilt} ({bullish:.0%} bullish) with {chatter} chatter."
        return AgentResult(
            agent=self.name,
            score=score,
            confidence=0.35 if ctx.bundle.is_synthetic else 0.5,
            summary=summary,
            signals=signals,
            metrics={f"soc_{k}": v for k, v in components.items()},
        )
