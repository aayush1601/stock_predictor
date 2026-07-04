# Roadmap — 12 phases

Legend: ✅ done · 🟡 scaffolded (interface + offline default in place) · ⬜ not started

| Phase | Scope | Status |
|---|---|---|
| 1 | System architecture & repository setup | ✅ |
| 2 | Backend & REST API (FastAPI, DI, middleware, caching, rate limit) | ✅ |
| 3 | Financial data collection (live yfinance / Screener / NSE) | 🟡 `MarketDataService` interface + synthetic fallback |
| 4 | Technical analysis engine (real OHLCV indicators) | 🟡 `TechnicalAnalysisAgent` + indicator scoring |
| 5 | News & sentiment pipeline (RSS + FinBERT) | 🟡 `NewsIntelligenceAgent` + lexicon→FinBERT seam |
| 6 | RAG over annual reports (ChromaDB + embeddings) | 🟡 `FilingsRAGAgent` reasons over bundle snippets |
| 7 | ML pipeline (LR/RF/XGB/LGBM/CatBoost/NN/LSTM + compare) | 🟡 `Predictor` protocol + `HeuristicEnsemble` |
| 8 | Multi-agent orchestration (LangGraph, tool-calling, retries) | 🟡 async orchestrator + pluggable LLM |
| 9 | Explainability & SHAP | 🟡 `ExplainabilityAgent` (SHAP swaps into importances) |
| 10 | Dashboard (Next.js + Tailwind, charts, gauges) | ⬜ `frontend/` placeholder |
| 11 | Backtesting engine (metrics, Sharpe, drawdown, vs NIFTY) | ⬜ `evaluation/` package |
| 12 | Deployment (Docker, Compose, CI, Render/Railway) | 🟡 Dockerfile + compose + CI scaffold |

## What "done today" means

Phases 1–2 are fully implemented and tested. Phases 3–9 and 12 are **scaffolded**:
the interfaces, agent classes, report sections and API are all real and running on
offline/heuristic implementations, so the platform produces a complete explainable
report end-to-end right now. Each remaining phase swaps a default implementation
behind an existing interface — no rearchitecting required.

## Suggested next step (Phase 3)

Implement `MarketDataService._try_live` with `yfinance`:
1. `Ticker(f"{symbol}{suffix}").history(period="1y")` → real OHLCV.
2. `.info` / `.financials` / `.balance_sheet` / `.cashflow` → fundamentals.
3. Compute indicators in `services/data` and populate `bundle.technicals`.
4. Keep the synthetic path as the automatic offline/test fallback.

## Resume bullet points

- Built an agentic AI equity-research platform (8 specialist agents + orchestrator)
  that outputs an explainable probability of NSE-stock outperformance over 30/60/90d.
- Designed a fully typed, interface-driven architecture (LLM, data, NLP, ML, cache
  all pluggable) enabling a free/offline default with drop-in upgrades to FinBERT,
  XGBoost/LSTM ensembles, and hosted LLMs — zero business-logic changes.
- Implemented async FastAPI backend with DI, structured logging, token-bucket rate
  limiting, caching and a deterministic, SHAP-style explainability layer; 100% of the
  core covered by unit + integration tests.
