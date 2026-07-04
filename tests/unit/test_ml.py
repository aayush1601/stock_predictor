"""Tests for the Phase 7 ML pipeline (dataset, predictor, registry, training)."""
import pytest

from models.ml import HeuristicEnsemble, LinearModelPredictor, load_predictor
from models.ml.features import AGENT_FEATURES
from training.dataset import build_dataset


# ── Dataset ──────────────────────────────────────────────────────────────
def test_dataset_shape_and_balance():
    X, y = build_dataset(500, seed=1)
    assert len(X) == len(y) == 500
    assert set(AGENT_FEATURES) <= set(X[0])
    # Both classes present and not wildly degenerate.
    frac = sum(y) / len(y)
    assert 0.2 < frac < 0.8
    assert all(-1.0 <= v <= 1.0 for v in X[0].values())


def test_dataset_deterministic():
    assert build_dataset(200, seed=7)[1] == build_dataset(200, seed=7)[1]


# ── LinearModelPredictor (dependency-free) ───────────────────────────────
def _toy_predictor() -> LinearModelPredictor:
    weights = {f: 0.0 for f in AGENT_FEATURES}
    weights["financial_score"] = 2.0
    weights["risk_score"] = -2.0
    return LinearModelPredictor(
        weights=weights, intercept=0.0,
        mean={f: 0.0 for f in AGENT_FEATURES},
        std={f: 1.0 for f in AGENT_FEATURES},
    )


def test_linear_predictor_direction_and_bounds():
    p = _toy_predictor()
    bull = {f: 0.0 for f in AGENT_FEATURES} | {"financial_score": 0.9, "risk_score": -0.9}
    bear = {f: 0.0 for f in AGENT_FEATURES} | {"financial_score": -0.9, "risk_score": 0.9}
    assert p.predict_proba(bull) > 0.6
    assert p.predict_proba(bear) < 0.4
    assert 0.0 <= p.predict_proba({}) <= 1.0


def test_linear_predictor_importances_normalized():
    p = _toy_predictor()
    imp = p.feature_importances({"financial_score": 0.5, "risk_score": -0.5})
    assert pytest.approx(sum(abs(v) for v in imp.values()), rel=1e-3) == 1.0


def test_linear_predictor_roundtrip(tmp_path):
    p = _toy_predictor()
    path = tmp_path / "m.json"
    p.save(path)
    loaded = LinearModelPredictor.load(path)
    feats = {"financial_score": 0.7, "risk_score": -0.3}
    assert loaded.predict_proba(feats) == pytest.approx(p.predict_proba(feats))


# ── Registry ─────────────────────────────────────────────────────────────
def test_registry_falls_back_without_artifact(tmp_path):
    pred = load_predictor(str(tmp_path / "does_not_exist.json"))
    assert isinstance(pred, HeuristicEnsemble)


def test_registry_loads_saved_artifact(tmp_path):
    path = tmp_path / "model.json"
    _toy_predictor().save(path)
    pred = load_predictor(str(path))
    assert isinstance(pred, LinearModelPredictor)


# ── Training harness (needs sklearn) ─────────────────────────────────────
def test_training_runs_and_learns(tmp_path):
    pytest.importorskip("sklearn")
    from training.train import train

    report = train(
        n_samples=800, seed=3,
        model_path=tmp_path / "model.json",
        metrics_path=tmp_path / "metrics.json",
    )
    assert "logistic_regression" in report["comparison"]
    # The signal is learnable → best model beats random.
    assert report["comparison"][report["best_model"]]["roc_auc"] > 0.6
    # Deployed artifact loads and predicts.
    pred = load_predictor(str(tmp_path / "model.json"))
    assert isinstance(pred, LinearModelPredictor)
    assert 0.0 <= pred.predict_proba({f: 0.5 for f in AGENT_FEATURES}) <= 1.0
