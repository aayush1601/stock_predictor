import type { Direction, Rating, RiskLevel } from "./types";

export const pct = (x: number, digits = 0) => `${(x * 100).toFixed(digits)}%`;

export const signed = (x: number, digits = 2) =>
  `${x >= 0 ? "+" : ""}${x.toFixed(digits)}`;

export const scoreColor = (s: number) =>
  s > 0.15 ? "#10b981" : s < -0.15 ? "#f43f5e" : "#94a3b8";

export const RATING_STYLES: Record<Rating, string> = {
  STRONG_BUY: "bg-emerald-500 text-white",
  BUY: "bg-emerald-400 text-emerald-950",
  HOLD: "bg-amber-400 text-amber-950",
  SELL: "bg-rose-400 text-rose-950",
  STRONG_SELL: "bg-rose-600 text-white",
};

export const DIR_COLOR: Record<Direction, string> = {
  BULLISH: "text-emerald-500",
  BEARISH: "text-rose-500",
  NEUTRAL: "text-slate-400",
};

export const RISK_COLOR: Record<RiskLevel, string> = {
  LOW: "text-emerald-500",
  MEDIUM: "text-amber-500",
  HIGH: "text-rose-500",
};
