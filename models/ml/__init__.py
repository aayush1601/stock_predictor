"""ML predictor interface, heuristic baseline, and trained-model loading.

The :class:`Predictor` protocol is the seam between the agent layer and machine
learning. :class:`HeuristicEnsemble` is the transparent offline baseline;
:class:`LinearModelPredictor` is the dependency-free deployable trained in Phase 7.
:func:`load_predictor` serves whichever is available, so swapping models never
touches the orchestrator or agents.
"""
from .base import Predictor
from .explain import explain_prediction, occlusion_importances
from .features import AGENT_FEATURES
from .heuristic import HeuristicEnsemble
from .linear import LinearModelPredictor
from .registry import load_predictor

__all__ = [
    "Predictor",
    "HeuristicEnsemble",
    "LinearModelPredictor",
    "load_predictor",
    "AGENT_FEATURES",
    "explain_prediction",
    "occlusion_importances",
]
