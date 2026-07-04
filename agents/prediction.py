"""Prediction Agent — fuses all specialist results into a probability + rating.

It builds a feature vector from agent scores + raw metrics, asks the injected
:class:`Predictor` for an outperformance probability, and derives a discrete rating.
The prediction is never random: it is a deterministic function of the agent outputs.
"""
from __future__ import annotations

from backend.app.schemas.common import AgentResult, Rating, RiskLevel
from backend.app.schemas.report import Prediction
from models.ml import HeuristicEnsemble, Predictor


class PredictionAgent:
    name = "prediction"

    def __init__(self, predictor: Predictor | None = None) -> None:
        self._predictor = predictor or HeuristicEnsemble()

    @staticmethod
    def build_features(results: list[AgentResult]) -> dict[str, float]:
        """Flatten agent scores + metrics into one feature dict for the model."""
        features: dict[str, float] = {}
        for r in results:
            features[f"{r.agent}_score"] = r.score
            features[f"{r.agent}_confidence"] = r.confidence
            features.update(r.metrics)
        return features

    @staticmethod
    def _rating(prob: float) -> Rating:
        if prob >= 0.68:
            return Rating.strong_buy
        if prob >= 0.56:
            return Rating.buy
        if prob >= 0.44:
            return Rating.hold
        if prob >= 0.32:
            return Rating.sell
        return Rating.strong_sell

    def predict(
        self, results: list[AgentResult], horizon_days: int
    ) -> tuple[Prediction, float, RiskLevel, dict[str, float]]:
        features = self.build_features(results)
        prob = self._predictor.predict_proba(features)

        # Composite score: confidence-weighted mean of agent scores (excl. risk sign dup).
        num = sum(r.score * max(r.confidence, 0.05) for r in results)
        den = sum(max(r.confidence, 0.05) for r in results) or 1.0
        composite = max(-1.0, min(1.0, num / den))

        risk_result = next((r for r in results if r.agent == "risk"), None)
        risk_points = risk_result.metrics.get("risk_points", 0.0) if risk_result else 0.0
        risk_level = (
            RiskLevel.high if risk_points >= 3.0
            else RiskLevel.medium if risk_points >= 1.2
            else RiskLevel.low
        )

        # Confidence: mean agent confidence, nudged toward extremes by decisiveness.
        mean_conf = den / len(results) if results else 0.0
        decisiveness = abs(prob - 0.5) * 2
        confidence = round(min(0.95, 0.5 * mean_conf + 0.5 * decisiveness), 3)

        prediction = Prediction(
            horizon_days=horizon_days,
            outperform_probability=round(prob, 4),
            rating=self._rating(prob),
            confidence=confidence,
            model_name=self._predictor.name,
        )
        return prediction, round(composite, 4), risk_level, features
