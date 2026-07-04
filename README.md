# Agentic AI Equity Research Platform 🇮🇳

An end-to-end, multi-agent AI system that analyzes an Indian-listed company (NSE/BSE)
the way a junior equity-research analyst would — fundamentals, valuation, technicals,
news, filings (RAG), sentiment, macro and risk — and produces an **explainable
probability that the stock will outperform the NIFTY 50 over a 30 / 60 / 90-day horizon.**

The output is a **professional research report**, not a naked BUY/SELL flag. Every
prediction ships with its top drivers, confidence, positive/negative signals and risks.

> **Status: all 12 phases implemented.** Architecture & async backend; graph (DAG)
> orchestration of 8 agents with LangGraph-optional execution; live NSE data
> (yfinance) + in-repo technical indicators; live RSS news + event classifier +
> FinBERT-seam sentiment; RAG over filings (chunk→embed→retrieve with citations); a
> train/compare ML pipeline deploying a dependency-free model behind the predictor
> seam; unified SHAP-capable explainability; a backtesting engine (Sharpe / drawdown
> vs NIFTY & Buy-and-Hold); a zero-build React dashboard at `/dashboard`; and
> container/CI/Render/Railway deployment. Everything **runs today**, offline, with
> free/heuristic defaults that upgrade to hosted LLMs / FinBERT / ChromaDB /
> XGBoost / LangGraph by config or `pip install`. See `docs/ROADMAP.md`.

---

## Why this design

- **Free / offline-first.** Default stack uses `yfinance`, local FinBERT and
  heuristic agents — no paid API keys required. Every external call (LLM, paid data)
  sits behind a pluggable interface so you can upgrade without touching business logic.
- **True agentic architecture.** A central `OrchestratorAgent` fans work out to
  specialist agents, each emitting a **typed, scored, explainable** result. A
  `PredictionAgent` fuses them; an `ExplainabilityAgent` narrates the decision.
- **Production-shaped.** Async FastAPI, typed Pydantic schemas everywhere, structured
  logging, caching, rate limiting, dependency injection, tests, Docker.

## Architecture (high level)

```
User / Dashboard
      │  POST /api/v1/analyze { ticker, horizon }
      ▼
┌─────────────────────────┐
│   Orchestrator Agent     │  plans → runs specialists (parallel) → fuses
└─────────────────────────┘
   │  │  │  │  │  │  │  │
   ▼  ▼  ▼  ▼  ▼  ▼  ▼  ▼
 Financial │ Valuation │ Technical │ News │ Filings(RAG) │ Sentiment │ Macro │ Risk
   agents each return AgentResult{ score, confidence, signals[], evidence[] }
                              │
                              ▼
                     Prediction Agent  (ensemble ML: LR/RF/XGB/LGBM/CatBoost/NN/LSTM)
                              │
                              ▼
                   Explainability Agent (SHAP + narrative)
                              │
                              ▼
                    ResearchReport (JSON → PDF/dashboard)
```

Full diagrams: [`docs/diagrams/`](docs/diagrams). Design notes: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Repository layout

| Folder | Purpose |
|---|---|
| `backend/` | FastAPI app: REST API, DI, middleware, routers |
| `agents/` | Base agent + specialist agents + orchestrator |
| `services/` | Data providers, NLP, scoring — reusable infra |
| `models/` | ML models, ensembling, training artifacts |
| `pipelines/` | Feature-engineering & inference pipelines |
| `rag/` | RAG over annual reports / transcripts (ChromaDB) |
| `training/` | Training scripts, dataset builders |
| `evaluation/` | Backtesting, metrics, benchmarking |
| `database/` | SQLAlchemy models + migrations |
| `prompts/` | Versioned LLM prompt templates |
| `frontend/` | Next.js + Tailwind dashboard |
| `tests/` | Unit + integration tests |
| `docs/` | Architecture, API, roadmap, diagrams |
| `deployment/` | Docker, compose, CI |

## Quickstart

```bash
# 1. Create the environment
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # or: pip install -e ".[dev]"

# 2. Configure (all optional — sensible offline defaults exist)
cp .env.example .env

# 3. Run the API
uvicorn backend.app.main:app --reload --port 8000
# → http://localhost:8000/docs

# 4. Try it
curl -X POST http://localhost:8000/api/v1/analyze \
  -H 'content-type: application/json' \
  -d '{"ticker": "TCS", "horizon_days": 30}'

# 5. Tests
pytest -q
```

## Tech stack

Python 3.10+ · FastAPI · Pydantic v2 · yfinance · pandas · scikit-learn ·
XGBoost/LightGBM/CatBoost · FinBERT (transformers) · ChromaDB · SHAP ·
LangGraph (orchestration, pluggable) · PostgreSQL · Redis · Next.js · TailwindCSS · Docker.

## Roadmap

See [`docs/ROADMAP.md`](docs/ROADMAP.md) for the 12-phase plan and current status.

## Disclaimer

Educational / portfolio project. **Not investment advice.** No warranty. Do your own research.
