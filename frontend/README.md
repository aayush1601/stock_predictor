# Frontend (Phase 10)

Next.js + TailwindCSS dashboard — **not yet implemented**. Planned views:

- **Analyze**: ticker search → research report with prediction gauge, confidence
  gauge, risk meter, sentiment gauge.
- **Charts**: candlestick + technical overlays, revenue/cash-flow bars.
- **Agents**: per-agent status cards with score, confidence and signals.
- **Explainability**: SHAP-style feature-importance bar chart + ranked drivers.
- Dark mode, responsive.

It will consume the existing REST API:

```
POST /api/v1/analyze  { ticker, horizon_days, market }
GET  /api/v1/analyze/{ticker}?horizon_days=30
GET  /health
```

Scaffold when starting Phase 10:

```bash
npx create-next-app@latest frontend --ts --tailwind --app
```
