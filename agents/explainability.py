"""Explainability Agent — turns the prediction into a defensible narrative.

Combines model feature-importances with the human-readable signals every agent
already emitted, so the report always answers "why?". No prediction ships without
one of these.
"""
from __future__ import annotations

from backend.app.schemas.common import AgentResult, Signal, SignalDirection
from backend.app.schemas.report import Explanation, Prediction
from models.ml import Predictor
from models.ml.explain import explain_prediction


class ExplainabilityAgent:
    name = "explainability"

    def __init__(self, predictor: Predictor) -> None:
        self._predictor = predictor

    def explain(
        self,
        results: list[AgentResult],
        prediction: Prediction,
        features: dict[str, float],
    ) -> Explanation:
        importances = explain_prediction(self._predictor, features)

        # Collect and rank all agent signals by (weight × agent influence).
        agent_influence = {f"{r.agent}_score": abs(importances.get(f"{r.agent}_score", 0.0))
                           for r in results}
        all_signals: list[Signal] = []
        for r in results:
            infl = 0.5 + agent_influence.get(f"{r.agent}_score", 0.0)
            for sig in r.signals:
                all_signals.append(
                    sig.model_copy(update={"weight": round(sig.weight * infl, 4)})
                )

        positives = sorted(
            [s for s in all_signals if s.direction == SignalDirection.bullish],
            key=lambda s: s.weight, reverse=True,
        )[:5]
        negatives = sorted(
            [s for s in all_signals if s.direction == SignalDirection.bearish],
            key=lambda s: s.weight, reverse=True,
        )[:5]

        prob = prediction.outperform_probability
        lead = (
            f"The model estimates a {prob:.0%} probability of outperforming the benchmark "
            f"over {prediction.horizon_days} days → rating {prediction.rating.value}."
        )
        top_reasons = [lead]
        top_reasons += [f"➕ {s.label}: {s.detail}" for s in positives[:3]]
        top_reasons += [f"➖ {s.label}: {s.detail}" for s in negatives[:3]]

        return Explanation(
            top_reasons=top_reasons,
            positive_signals=positives,
            negative_signals=negatives,
            feature_importances=dict(
                sorted(importances.items(), key=lambda kv: abs(kv[1]), reverse=True)[:10]
            ),
            recommended_horizon_days=prediction.horizon_days,
        )
