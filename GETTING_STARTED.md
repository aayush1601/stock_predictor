# Getting started — run it step by step

Everything below runs **offline** with free defaults. macOS/Linux shown; on Windows
use `py` and `.venv\Scripts\activate`.

## 0. Prerequisites
- Python 3.10+ (`python3 --version`)
- A terminal, opened in the project folder:
  ```bash
  cd ~/Claude/Projects/stock_predictor
  ```

## 1. Create a fresh virtual environment
> A `.venv` may already exist in the folder — delete it first for a clean start:
> `rm -rf .venv`
```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
```

## 2. Install the core dependencies (fast, ~1 min)
```bash
pip install -r requirements.txt
```
This is enough to run the API, the dashboard, and the trained model — all offline.

## 3. Run the API
```bash
uvicorn backend.app.main:app --reload --port 8000
```
Leave this running. You should see startup logs ending in `Application startup complete`.

## 4. Open it in a browser
- **Dashboard:** http://localhost:8000/dashboard
- **Interactive API docs (Swagger):** http://localhost:8000/docs
- **Health check:** http://localhost:8000/health

On the dashboard, type a ticker (e.g. `TCS`, `RELIANCE`, `INFY`), pick a horizon,
and click **Analyze**.

## 4b. Run the Next.js dashboard (recommended UI)
In a **second terminal** (keep the API running in the first):
```bash
cd ~/Claude/Projects/stock_predictor/frontend
npm install                        # first time only (~1 min)
cp .env.local.example .env.local   # points at http://localhost:8000
npm run dev                         # → http://localhost:3000
```
Candlestick chart, gauges, agent cards, SHAP bars, dark mode. If you don't want to
install Node, the backend also serves the simpler single-file dashboard at
http://localhost:8000/dashboard.

## 5. Call the API directly (optional)
In a second terminal:
```bash
curl -X POST http://localhost:8000/api/v1/analyze \
  -H 'content-type: application/json' \
  -d '{"ticker":"TCS","horizon_days":30}'
```

## 6. Run the tests
```bash
pip install scikit-learn          # unlocks the ML tests
pytest -q                          # → ~72 passing
```

## 7. Train / compare the ML models (optional)
```bash
pip install scikit-learn lightgbm  # + optionally: xgboost catboost
python -m training.train
```
Prints a model comparison table and writes `models/artifacts/model.json`, which the
API auto-loads on next start (served as `logistic_v1`).

## 8. Run the backtest (optional)
```bash
python -m evaluation.backtest
```
Prints classification + investment metrics (Sharpe, drawdown) vs NIFTY 50 & Buy-and-Hold.

## 9. Try graph (DAG) orchestration (optional)
```bash
ORCHESTRATOR=graph uvicorn backend.app.main:app --reload --port 8000
```
Same results, executed as an explicit agent graph (see `agents/graph.py`).

## 10. Turn on the heavier, "real" features (optional)
```bash
pip install -r requirements-ml.txt   # yfinance, FinBERT, chromadb, xgboost, torch…
```
- **Live NSE data:** works automatically (`DATA_USE_LIVE=true`) once yfinance is
  installed and the machine can reach Yahoo Finance.
- **FinBERT sentiment:** auto-activates once `transformers` is installed.
- **Semantic RAG + persistence:** `sentence-transformers` + `chromadb`.

No code changes — each upgrade sits behind an existing interface.

## 11. Run in Docker (optional)
```bash
docker compose -f deployment/docker/docker-compose.yml up --build
# → http://localhost:8000/dashboard
```

---

### Troubleshooting
- **`command not found: uvicorn`** → activate the venv (step 1) and re-run step 2.
- **`ModuleNotFoundError`** → make sure you're in the project root (`backend/` should
  be visible with `ls`) and the venv is active.
- **Dashboard shows "API unreachable"** → the backend isn't running (step 3) or the
  port differs; set the API-base field on the dashboard to match.
- **Live tickers show synthetic data** → yfinance isn't installed (step 10) or the
  network is blocked; the app falls back to synthetic on purpose.
