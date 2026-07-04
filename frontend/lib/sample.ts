import type { Candle, PricesResponse, ResearchReport } from "./types";

// Bundled fallback so the UI renders even when the backend is offline.
export const SAMPLE_REPORT: ResearchReport = {
  ticker: "TCS",
  company_name: "Tata Consultancy Services Ltd",
  market: "IN",
  benchmark: "^NSEI",
  as_of: new Date().toISOString(),
  composite_score: 0.106,
  risk_level: "LOW",
  prediction: {
    horizon_days: 30,
    outperform_probability: 0.538,
    rating: "HOLD",
    confidence: 0.41,
    model_name: "logistic_v1",
  },
  explanation: {
    top_reasons: [
      "The model estimates a 54% probability of outperforming the benchmark over 30 days → rating HOLD.",
      "➕ Management guidance: Board confident on demand; mid-to-high teens growth.",
      "➕ Competitive moat: differentiated delivery model, long client relationships.",
      "➖ Valuation: PE 34.0 vs sector 24.4 — premium.",
      "➖ ROE: Weak ROE at 5%.",
    ],
    positive_signals: [
      { label: "Management guidance", direction: "BULLISH", detail: "Board confident on demand; mid-to-high teens growth", weight: 0.8 },
      { label: "News: order win", direction: "BULLISH", detail: "TCS wins large multi-year order from European bank", weight: 0.7 },
      { label: "Macro backdrop", direction: "BULLISH", detail: "GDP 6.3%, FII flow positive", weight: 0.5 },
    ],
    negative_signals: [
      { label: "Valuation", direction: "BEARISH", detail: "PE 34.0 vs sector 24.4 — premium", weight: 0.6 },
      { label: "ROE", direction: "BEARISH", detail: "Weak ROE at 5%", weight: 0.5 },
    ],
    feature_importances: {
      valuation_score: -0.22,
      filings_score: 0.23,
      financial_score: -0.16,
      sentiment_score: 0.11,
      news_score: 0.1,
      technical_score: 0.09,
      macro_score: 0.06,
      risk_score: -0.03,
    },
    recommended_horizon_days: 30,
  },
  agent_results: [
    { agent: "financial", score: -0.22, confidence: 0.5, summary: "Mixed fundamentals: ROE 5%, revenue growth 1%, D/E 0.13, FCF margin 13%.", signals: [], metrics: {}, evidence: [], warnings: [], generated_at: "" },
    { agent: "valuation", score: -0.42, confidence: 0.5, summary: "Looks expensive: PE 34.0 (sector 24.4), EV/EBITDA 18, DCF upside -27%.", signals: [], metrics: {}, evidence: [], warnings: [], generated_at: "" },
    { agent: "technical", score: 0.25, confidence: 0.55, summary: "Range-bound: RSI 58, ADX 41, -1% from 52-week high.", signals: [], metrics: {}, evidence: [], warnings: [], generated_at: "" },
    { agent: "news", score: 0.29, confidence: 0.45, summary: "News flow positive across 2 items. Themes: order_win, results.", signals: [], metrics: {}, evidence: [], warnings: [], generated_at: "" },
    { agent: "filings", score: 0.94, confidence: 0.6, summary: "Management tone optimistic across 6 indexed passages.", signals: [], metrics: {}, evidence: [], warnings: [], generated_at: "" },
    { agent: "sentiment", score: 0.57, confidence: 0.35, summary: "Retail community bullish (60% bullish) with normal chatter.", signals: [], metrics: {}, evidence: [], warnings: [], generated_at: "" },
    { agent: "macro", score: 0.34, confidence: 0.5, summary: "Macro backdrop supportive: GDP 6.3%, CPI 4.2%, FII flow +1.0.", signals: [], metrics: {}, evidence: [], warnings: [], generated_at: "" },
    { agent: "risk", score: -0.12, confidence: 0.6, summary: "Risk level: LOW (1 flag). High volatility.", signals: [], metrics: {}, evidence: [], warnings: [], generated_at: "" },
  ],
  disclaimer: "Educational project. Not investment advice.",
};

// Deterministic sample candles for the chart fallback.
export function sampleCandles(days = 180, start = 3800): PricesResponse {
  const candles: Candle[] = [];
  let prev = start;
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff - 0.5;
  };
  const base = new Date();
  base.setDate(base.getDate() - days);
  for (let i = 0; i < days; i++) {
    const d = new Date(base);
    d.setDate(base.getDate() + i);
    if (d.getDay() === 0 || d.getDay() === 6) continue;
    const close = prev * (1 + rand() * 0.03 + 0.0004);
    const high = Math.max(prev, close) * (1 + Math.abs(rand()) * 0.01);
    const low = Math.min(prev, close) * (1 - Math.abs(rand()) * 0.01);
    candles.push({
      time: d.toISOString().slice(0, 10),
      open: +prev.toFixed(2),
      high: +high.toFixed(2),
      low: +low.toFixed(2),
      close: +close.toFixed(2),
      volume: Math.round(800000 + Math.abs(rand()) * 600000),
    });
    prev = close;
  }
  return { ticker: "TCS", currency: "INR", is_synthetic: true, candles };
}
