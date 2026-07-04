// Types mirroring the FastAPI response schemas (backend/app/schemas).

export type Rating =
  | "STRONG_BUY"
  | "BUY"
  | "HOLD"
  | "SELL"
  | "STRONG_SELL";

export type RiskLevel = "LOW" | "MEDIUM" | "HIGH";
export type Direction = "BULLISH" | "BEARISH" | "NEUTRAL";

export interface Signal {
  label: string;
  direction: Direction;
  detail: string;
  weight: number;
}

export interface Evidence {
  source: string;
  snippet?: string | null;
  url?: string | null;
}

export interface AgentResult {
  agent: string;
  score: number;
  confidence: number;
  summary: string;
  signals: Signal[];
  metrics: Record<string, number>;
  evidence: Evidence[];
  warnings: string[];
  generated_at: string;
}

export interface Prediction {
  horizon_days: number;
  outperform_probability: number;
  rating: Rating;
  confidence: number;
  model_name: string;
}

export interface Explanation {
  top_reasons: string[];
  positive_signals: Signal[];
  negative_signals: Signal[];
  feature_importances: Record<string, number>;
  recommended_horizon_days?: number | null;
}

export interface ResearchReport {
  ticker: string;
  company_name?: string | null;
  market: string;
  benchmark: string;
  as_of: string;
  prediction: Prediction;
  explanation: Explanation;
  risk_level: RiskLevel;
  composite_score: number;
  agent_results: AgentResult[];
  disclaimer: string;
}

export interface AnalyzeResponse {
  report: ResearchReport;
  elapsed_ms: number;
}

export interface Candle {
  time: string; // YYYY-MM-DD
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface PricesResponse {
  ticker: string;
  currency: string;
  is_synthetic: boolean;
  candles: Candle[];
}

export function directionOf(score: number): Direction {
  if (score > 0.15) return "BULLISH";
  if (score < -0.15) return "BEARISH";
  return "NEUTRAL";
}
