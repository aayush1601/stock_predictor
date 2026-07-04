"""Classification metrics used by training (Phase 7) and backtesting (Phase 11)."""
from __future__ import annotations

from collections.abc import Sequence


def classification_metrics(
    y_true: Sequence[int], y_proba: Sequence[float], *, threshold: float = 0.5
) -> dict[str, float]:
    """Return accuracy/precision/recall/F1/ROC-AUC + confusion-matrix counts."""
    from sklearn.metrics import (
        accuracy_score,
        f1_score,
        precision_score,
        recall_score,
        roc_auc_score,
    )

    y_pred = [1 if p >= threshold else 0 for p in y_proba]
    tp = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == 1 and p == 1)
    tn = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == 0 and p == 0)
    fp = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == 1 and p == 0)

    # ROC-AUC needs both classes present.
    try:
        auc = float(roc_auc_score(y_true, y_proba)) if len(set(y_true)) > 1 else float("nan")
    except ValueError:
        auc = float("nan")

    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(auc, 4),
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
    }
