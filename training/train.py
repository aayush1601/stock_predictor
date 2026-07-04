"""Train, compare and export the outperformance model (Phase 7).

Pipeline:
1. Build the labelled dataset.
2. Train every available model (LR / RF / GBM / XGBoost / LightGBM / CatBoost).
3. Evaluate each on a held-out split (accuracy, precision, recall, F1, ROC-AUC).
4. Pick the best by ROC-AUC and print the comparison.
5. Export a **dependency-free** logistic artifact (standardizer + coefficients) that
   the serving path loads via :class:`LinearModelPredictor` — no sklearn at inference.

Run:  ``python -m training.train``
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from evaluation.metrics import classification_metrics
from models.ml.features import AGENT_FEATURES
from models.ml.linear import LinearModelPredictor
from models.ml.zoo import available_models
from training.dataset import build_dataset, to_matrix

ARTIFACT_DIR = Path("models/artifacts")
MODEL_PATH = ARTIFACT_DIR / "model.json"
METRICS_PATH = ARTIFACT_DIR / "metrics.json"


def _standardizer(matrix: np.ndarray) -> tuple[dict[str, float], dict[str, float]]:
    mean = matrix.mean(axis=0)
    std = matrix.std(axis=0)
    std[std == 0] = 1.0
    return (
        dict(zip(AGENT_FEATURES, mean.tolist(), strict=True)),
        dict(zip(AGENT_FEATURES, std.tolist(), strict=True)),
    )


def train(
    *,
    n_samples: int = 4000,
    seed: int = 42,
    test_size: float = 0.25,
    model_path: Path = MODEL_PATH,
    metrics_path: Path = METRICS_PATH,
) -> dict:
    """Run the full training + comparison, export artifacts, return the report."""
    from sklearn.model_selection import train_test_split

    X, y = build_dataset(n_samples, seed=seed)
    Xm = to_matrix(X)
    y_arr = np.array(y)

    X_tr, X_te, y_tr, y_te = train_test_split(
        Xm, y_arr, test_size=test_size, random_state=seed, stratify=y_arr
    )

    # Standardize using the *training* split (no leakage) for the comparison.
    mean = X_tr.mean(axis=0)
    std = X_tr.std(axis=0)
    std[std == 0] = 1.0
    X_tr_s = (X_tr - mean) / std
    X_te_s = (X_te - mean) / std

    results: dict[str, dict] = {}
    for name, model in available_models().items():
        model.fit(X_tr_s, y_tr)
        proba = model.predict_proba(X_te_s)[:, 1]
        results[name] = classification_metrics(y_te.tolist(), proba.tolist())

    best_name = max(results, key=lambda k: (results[k]["roc_auc"], results[k]["f1"]))

    # Deployable artifact: a logistic model refit on ALL data (dependency-free serve).
    from sklearn.linear_model import LogisticRegression

    full_mean, full_std = _standardizer(Xm)
    fm = np.array([full_mean[f] for f in AGENT_FEATURES])
    fs = np.array([full_std[f] for f in AGENT_FEATURES])
    Xm_s = (Xm - fm) / fs
    lr = LogisticRegression(max_iter=1000).fit(Xm_s, y_arr)
    weights = dict(zip(AGENT_FEATURES, lr.coef_[0].tolist(), strict=True))

    predictor = LinearModelPredictor(
        weights=weights,
        intercept=float(lr.intercept_[0]),
        mean=full_mean,
        std=full_std,
        name="logistic_v1",
        metadata={
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "n_samples": n_samples,
            "best_model": best_name,
            "best_model_metrics": results[best_name],
            "deployed_model": "logistic_regression",
            "note": (
                "Deployed model is the dependency-free logistic predictor. "
                f"Best by ROC-AUC in comparison: {best_name}."
            ),
        },
    )
    predictor.save(model_path)

    report = {
        "best_model": best_name,
        "comparison": results,
        "deployed": "logistic_v1",
        "features": AGENT_FEATURES,
        "n_samples": n_samples,
    }
    Path(metrics_path).parent.mkdir(parents=True, exist_ok=True)
    Path(metrics_path).write_text(json.dumps(report, indent=2))
    return report


def _print_table(report: dict) -> None:
    cols = ["accuracy", "precision", "recall", "f1", "roc_auc"]
    print(f"\n{'model':<20} " + " ".join(f"{c:>9}" for c in cols))
    print("-" * (21 + 10 * len(cols)))
    for name, m in sorted(report["comparison"].items(), key=lambda kv: -kv[1]["roc_auc"]):
        star = "  <- best" if name == report["best_model"] else ""
        print(f"{name:<20} " + " ".join(f"{m[c]:>9.4f}" for c in cols) + star)
    print(f"\nDeployed artifact: {MODEL_PATH}  (dependency-free logistic)")


if __name__ == "__main__":
    _print_table(train())
