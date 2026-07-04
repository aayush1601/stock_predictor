# Frontend

Two options — a full Next.js app (recommended) and a zero-build single file.

## Option A — Next.js + TailwindCSS app (recommended)

A real Next.js 14 (App Router) + TypeScript + Tailwind project with a candlestick
chart (lightweight-charts), radial gauges, risk/sentiment meters, per-agent cards and
SHAP-style importance bars.

```bash
cd frontend
npm install
cp .env.local.example .env.local          # NEXT_PUBLIC_API_BASE=http://localhost:8000
npm run dev                                 # → http://localhost:3000
```

Make sure the backend is running (`uvicorn backend.app.main:app --reload` from the
repo root). If the API is unreachable the app shows a bundled sample so it still
renders.

Scripts: `npm run dev`, `npm run build`, `npm start`, `npm run lint`, `npm run typecheck`.

### Structure

```
frontend/
  app/              # App Router: layout.tsx, page.tsx, globals.css
  components/       # Gauge, RiskMeter, AgentCard, ImportanceBars, SignalList,
                    #   VerdictBanner, Controls, ThemeToggle, PriceChart (candles), Card
  lib/              # types.ts (mirrors the API), api.ts, sample.ts, format.ts
```

Data comes from the FastAPI backend:

- `POST /api/v1/analyze { ticker, horizon_days, market }` → research report
- `GET  /api/v1/prices/{ticker}?days=180` → OHLCV candles for the chart

### Features
- Ticker + horizon (30/60/90) input, live queries to the API.
- Candlestick + volume price chart (lightweight-charts).
- Gauges: outperformance probability, model confidence, composite score, social sentiment.
- Risk meter, "why this call" reasons, per-agent cards, SHAP-style importance bars,
  positive/negative signal lists.
- Dark/light mode (persisted), fully responsive.

## Option B — zero-build single file

[`dashboard.html`](dashboard.html) is a self-contained React + Tailwind (CDN) page —
no `npm install`. The backend serves it at **http://localhost:8000/dashboard**, or
open the file directly. Handy for a quick look or screenshots; the Next.js app is the
production frontend.
