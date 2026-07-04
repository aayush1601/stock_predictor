"""Model zoo — the estimators the training harness compares.

scikit-learn models are always available; XGBoost / LightGBM / CatBoost are added
only if installed. This keeps the core light while letting the comparison scale up
on a fully-provisioned machine. Each entry is a fresh, unfitted sklearn-compatible
estimator (``fit`` / ``predict_proba``).
"""
from __future__ import annotations

from typing import Any

from backend.app.core.logging import get_logger

logger = get_logger("models.zoo")


def available_models() -> dict[str, Any]:
    """Return ``{name: estimator}`` for every model available in this environment."""
    from sklearn.ensemble import (
        GradientBoostingClassifier,
        RandomForestClassifier,
    )
    from sklearn.linear_model import LogisticRegression

    models: dict[str, Any] = {
        "logistic_regression": LogisticRegression(max_iter=1000, C=1.0),
        "random_forest": RandomForestClassifier(
            n_estimators=200, max_depth=6, random_state=0, n_jobs=-1
        ),
        "gradient_boosting": GradientBoostingClassifier(random_state=0),
    }

    _try_add_xgboost(models)
    _try_add_lightgbm(models)
    _try_add_catboost(models)
    logger.info("models_available", names=list(models))
    return models


def _try_add_xgboost(models: dict[str, Any]) -> None:
    try:
        from xgboost import XGBClassifier

        models["xgboost"] = XGBClassifier(
            n_estimators=300, max_depth=4, learning_rate=0.05,
            subsample=0.9, eval_metric="logloss", n_jobs=-1,
        )
    except ImportError:
        pass


def _try_add_lightgbm(models: dict[str, Any]) -> None:
    try:
        from lightgbm import LGBMClassifier

        models["lightgbm"] = LGBMClassifier(
            n_estimators=300, max_depth=5, learning_rate=0.05, verbose=-1, n_jobs=-1,
        )
    except ImportError:
        pass


def _try_add_catboost(models: dict[str, Any]) -> None:
    try:
        from catboost import CatBoostClassifier

        models["catboost"] = CatBoostClassifier(
            iterations=300, depth=5, learning_rate=0.05, verbose=False,
        )
    except ImportError:
        pass
