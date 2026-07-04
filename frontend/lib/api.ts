import { SAMPLE_REPORT, sampleCandles } from "./sample";
import type { AnalyzeResponse, PricesResponse, ResearchReport } from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE?.replace(/\/$/, "") || "http://localhost:8000";

export interface AnalyzeResult {
  report: ResearchReport;
  live: boolean;
  note: string;
}

export async function analyze(
  ticker: string,
  horizonDays: number,
  market = "IN",
): Promise<AnalyzeResult> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ticker, horizon_days: horizonDays, market }),
      cache: "no-store",
    });
    if (!res.ok) throw new Error(`API ${res.status}`);
    const data: AnalyzeResponse = await res.json();
    return { report: data.report, live: true, note: `Live · ${data.elapsed_ms} ms` };
  } catch (e) {
    const msg = e instanceof Error ? e.message : "unreachable";
    return {
      report: { ...SAMPLE_REPORT, ticker: ticker.toUpperCase() },
      live: false,
      note: `API ${msg} — showing sample`,
    };
  }
}

export async function fetchPrices(
  ticker: string,
  days = 180,
  market = "IN",
): Promise<PricesResponse> {
  try {
    const res = await fetch(
      `${API_BASE}/api/v1/prices/${encodeURIComponent(ticker)}?days=${days}&market=${market}`,
      { cache: "no-store" },
    );
    if (!res.ok) throw new Error(`API ${res.status}`);
    return await res.json();
  } catch {
    return sampleCandles(days);
  }
}

export { API_BASE };
