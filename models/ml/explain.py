"""Unified prediction explainability (Phase 9).

One entry point, :func:`explain_prediction`, returns per-feature attributions for any
:class:`Predictor`, choosing the most faithful method available:

* **exact** — linear / heuristic predictors expose closed-form contributions via
  ``feature_importances`` (true SHAP values for a linear model, no explainer needed);
* **shap** — if ``shap`` is installed and the predictor wraps an sklearn tree model
  (duck-typed ``sklearn_model``), use ``shap.TreeExplainer``;
* **occlusion** — a model-agnostic fallback that measures each feature's marginal
  effect on the predicted probability (works for literally any predictor).

The Explainability Agent calls this, so upgrading the deployed model to a tree
ensemble automatically upgrades the explanations too — no agent changes.
"""
from __future__ import annotations

from typing import Any

from .features import AGENT_FEATURES


def _normalize(contrib: dict[str, float]) -> dict[str, float]:
    magnitude = sum(abs(v) for v in contrib.values()) or 1.0
    return {k: round(v / magnitude, 4) for k, v in contrib.items()}


def occlusion_importances(predictor: Any, features: dict[str, float]) -> dict[str, float]:
    """Model-agnostic attribution: marginal effect of each feature vs a neutral 0."""
    base = predictor.predict_proba(features)
    contrib: dict[str, float] = {}
    for f in AGENT_FEATURES:
        if f not in features:
            continue
        occluded = dict(features)
        occluded[f] = 0.0
        contrib[f] = base - predictor.predict_proba(occluded)
    return _normalize(contrib)


def _shap_importances(predictor: Any, features: dict[str, float]) -> dict[str, float] | None:
    model = getattr(predictor, "sklearn_model", None)
    if model is None:
        return None
    try:
        import numpy as np
        import shap

        x = np.array([[features.get(f, 0.0) for f in AGENT_FEATURES]])
        explainer = shap.TreeExplainer(model)
        values = explainer.shap_values(x)
        row = values[1][0] if isinstance(values, list) else values[0]
        return _normalize(dict(zip(AGENT_FEATURES, [float(v) for v in row], strict=True)))
    except Exception:
        return None


def explain_prediction(
    predictor: Any, features: dict[str, float], *, method: str = "auto"
) -> dict[str, float]:
    """Return normalized per-feature attributions. ``method``: auto|exact|shap|occlusion."""
    if method in ("auto", "shap"):
        shap_out = _shap_importances(predictor, features)
        if shap_out is not None:
            return shap_out
    if method in ("auto", "exact") and hasattr(predictor, "feature_importances"):
        return predictor.feature_importances(features)
    return occlusion_importances(predictor, features)
