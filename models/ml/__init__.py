"""ML predictor interface + offline heuristic ensemble.

The :class:`Predictor` protocol is the seam between the agent layer and machine
learning. Phase 7 adds trained LogisticRegression / RandomForest / XGBoost /
LightGBM / CatBoost / LSTM predictors that implement the same protocol and are
loaded from ``models/artifacts``. Until then, :class:`HeuristicEnsemble` provides a
transparent, explainable baseline so the pipeline is complete today.
"""
from .base import Predictor
from .heuristic import HeuristicEnsemble

__all__ = ["Predictor", "HeuristicEnsemble"]
