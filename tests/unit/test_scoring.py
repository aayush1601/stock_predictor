"""Unit tests for the deterministic scoring helpers."""
from services.scoring import band_score, clamp, higher_better, lower_better, mean


def test_clamp_bounds():
    assert clamp(5) == 1.0
    assert clamp(-5) == -1.0
    assert clamp(0.3) == 0.3


def test_band_score_endpoints():
    assert band_score(0, 0, 10) == -1.0
    assert band_score(10, 0, 10) == 1.0
    assert band_score(5, 0, 10) == 0.0


def test_higher_vs_lower_better_are_inverses():
    assert higher_better(8, 0, 10) == -lower_better(8, 0, 10)


def test_band_score_degenerate_range():
    assert band_score(5, 3, 3) == 0.0


def test_mean_empty_is_zero():
    assert mean([]) == 0.0
    assert mean([1, 2, 3]) == 2.0
