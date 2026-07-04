"""Integration tests hitting the FastAPI app via TestClient."""
from fastapi.testclient import TestClient

from backend.app.main import create_app

client = TestClient(create_app())


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["llm_provider"] == "offline"


def test_root_banner():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "analyze" in resp.json()


def test_analyze_happy_path():
    resp = client.post("/api/v1/analyze", json={"ticker": "TCS", "horizon_days": 30})
    assert resp.status_code == 200
    report = resp.json()["report"]
    assert report["ticker"] == "TCS"
    assert 0.0 <= report["prediction"]["outperform_probability"] <= 1.0
    assert report["explanation"]["top_reasons"]
    assert report["risk_level"] in {"LOW", "MEDIUM", "HIGH"}


def test_analyze_invalid_horizon():
    resp = client.post("/api/v1/analyze", json={"ticker": "TCS", "horizon_days": 45})
    assert resp.status_code == 422  # pydantic validation


def test_analyze_get_wrapper():
    resp = client.get("/api/v1/analyze/RELIANCE?horizon_days=60")
    assert resp.status_code == 200
    assert resp.json()["report"]["ticker"] == "RELIANCE"
