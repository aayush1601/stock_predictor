"""Predictor registry — pick the serving model.

If a trained artifact exists on disk, serve the :class:`LinearModelPredictor` loaded
from it; otherwise fall back to the transparent :class:`HeuristicEnsemble`. This is
the switch that lets Phase 7 replace the heuristic with a learned model **without any
change to the orchestrator or agents**.
"""
from __future__ import annotations

from pathlib import Path

from backend.app.core.logging import get_logger

from .base import Predictor
from .heuristic import HeuristicEnsemble
from .linear import LinearModelPredictor

logger = get_logger("models.registry")

DEFAULT_ARTIFACT = "models/artifacts/model.json"


def load_predictor(artifact_path: str | None = DEFAULT_ARTIFACT) -> Predictor:
    """Return the trained predictor if its artifact exists, else the heuristic."""
    if artifact_path and Path(artifact_path).exists():
        try:
            predictor = LinearModelPredictor.load(artifact_path)
            logger.info("predictor_loaded", name=predictor.name, source=artifact_path)
            return predictor
        except Exception as exc:  # corrupt artifact → safe fallback
            logger.warning("predictor_load_failed", error=str(exc)[:160])
    logger.info("predictor_default", name="heuristic_ensemble_v1")
    return HeuristicEnsemble()
