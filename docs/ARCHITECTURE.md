# Architecture

## Principles

1. **Everything is typed and explainable.** Every specialist agent returns the same
   `AgentResult` contract (`score ∈ [-1,1]`, `confidence ∈ [0,1]`, `signals`,
   `metrics`, `evidence`). This uniformity is what lets the orchestrator, prediction
   and explainability layers stay generic.
2. **Free/offline by default, upgradeable by config.** Network- or key-dependent
   pieces (LLM, paid data, FinBERT, Redis, Postgres, Chroma) sit behind interfaces
   with dependency-free default implementations. Nothing in the business logic
   imports a vendor SDK directly.
3. **Failure isolation.** `BaseAgent.run` wraps each agent so a single failure
   returns a neutral result instead of crashing the report.
4. **Deterministic core.** Offline data is synthesized from a stable hash of the
   ticker, so the same input always produces the same report — demoable and testable.

## Request lifecycle (`POST /api/v1/analyze`)

```
HTTP → RateLimit MW → RequestLogging MW → analyze router
     → OrchestratorAgent.analyze(ticker, horizon, market)
         → MarketDataService.get_bundle()        # live yfinance OR synthetic
         → asyncio.gather(specialist.run() ...)   # 8 agents, in parallel
         → PredictionAgent.predict()              # features → Predictor → prob+rating
         → ExplainabilityAgent.explain()          # importances + ranked signals
     → ResearchReport (validated) → cache.set() → AnalyzeResponse
```

## The seams (where later phases plug in)

| Interface | Default (today) | Upgrade (phase) |
|---|---|---|
| `llm.base.LLMClient` | `OfflineLLMClient` (extractive) | OpenAI/Anthropic/Gemini (P8) |
| `services.data.MarketDataService` | synthetic bundle | live yfinance/Screener/NSE (P3) |
| `services.nlp.score_sentiment` | finance lexicon | FinBERT transformer (P5) |
| `models.ml.Predictor` | `HeuristicEnsemble` (logistic blend) | LR/RF/XGB/LGBM/CatBoost/LSTM (P7) |
| `core.cache.Cache` | in-memory TTL | Redis (P2+) |
| `rag/` | filing snippets in bundle | ChromaDB RAG over PDFs (P6) |

Because each is an interface, swapping an implementation changes **one factory**, not
the agents. That is the whole point of the design.

## The agent roster

| Agent | Weight | What it scores |
|---|---|---|
| Financial | 1.4 | growth, margins, ROE/ROCE, leverage, liquidity, FCF |
| Valuation | 1.2 | PE/PB/EV-EBITDA/PEG vs sector, DCF upside, margin of safety |
| Technical | 1.0 | golden/death cross, RSI, MACD, ADX, momentum, volume |
| News | 0.9 | event extraction + financial sentiment |
| Filings (RAG) | 0.8 | management guidance / outlook tone |
| Social sentiment | 0.6 | community bullish ratio + chatter |
| Macro | 0.7 | inflation, growth, FII flows, currency, sector momentum |
| Risk | 1.0 | red-flag detection → LOW/MEDIUM/HIGH |

The Prediction Agent blends the eight scores through weighted logistic regression
(`HeuristicEnsemble`); the Explainability Agent attributes the decision back to
agents and signals. See `docs/diagrams/`.
