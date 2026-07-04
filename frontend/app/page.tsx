"use client";

import { useCallback, useEffect, useState } from "react";
import dynamic from "next/dynamic";

import AgentCard from "@/components/AgentCard";
import Card from "@/components/Card";
import Controls from "@/components/Controls";
import Gauge from "@/components/Gauge";
import ImportanceBars from "@/components/ImportanceBars";
import RiskMeter from "@/components/RiskMeter";
import SignalList from "@/components/SignalList";
import ThemeToggle from "@/components/ThemeToggle";
import VerdictBanner from "@/components/VerdictBanner";
import { analyze, fetchPrices } from "@/lib/api";
import { SAMPLE_REPORT, sampleCandles } from "@/lib/sample";
import type { Candle, ResearchReport } from "@/lib/types";

// lightweight-charts needs the browser; load it client-only.
const PriceChart = dynamic(() => import("@/components/PriceChart"), { ssr: false });

export default function Home() {
  const [ticker, setTicker] = useState("TCS");
  const [horizon, setHorizon] = useState(30);
  const [report, setReport] = useState<ResearchReport>(SAMPLE_REPORT);
  const [candles, setCandles] = useState<Candle[]>(sampleCandles().candles);
  const [loading, setLoading] = useState(false);
  const [note, setNote] = useState("Bundled sample — click Analyze to query the API.");
  const [dark, setDark] = useState(true);

  useEffect(() => {
    const saved = typeof window !== "undefined" ? localStorage.getItem("theme") : null;
    if (saved) setDark(saved === "dark");
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    if (typeof window !== "undefined") localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);

  const runAnalysis = useCallback(async () => {
    setLoading(true);
    const [res, prices] = await Promise.all([
      analyze(ticker, horizon),
      fetchPrices(ticker, 180),
    ]);
    setReport(res.report);
    setCandles(prices.candles);
    setNote(res.note + (prices.is_synthetic ? " · synthetic prices" : " · live prices"));
    setLoading(false);
  }, [ticker, horizon]);

  useEffect(() => {
    runAnalysis();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const ex = report.explanation;
  const sentimentAgent = report.agent_results.find((a) => a.agent === "sentiment");
  const sentimentVal = sentimentAgent ? (sentimentAgent.score + 1) / 2 : 0.5;

  return (
    <main className="mx-auto max-w-6xl px-4 py-6">
      <header className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Agentic AI Equity Research</h1>
          <p className="text-sm text-slate-500">
            Multi-agent analysis for NSE/BSE · outperformance vs NIFTY 50
          </p>
        </div>
        <ThemeToggle dark={dark} onToggle={() => setDark(!dark)} />
      </header>

      <Card className="mb-6">
        <Controls
          ticker={ticker}
          horizon={horizon}
          loading={loading}
          onTicker={setTicker}
          onHorizon={setHorizon}
          onAnalyze={runAnalysis}
        />
        <p className="mt-3 text-xs text-amber-600 dark:text-amber-400">{note}</p>
      </Card>

      <Card className="mb-6">
        <VerdictBanner report={report} />
      </Card>

      <Card className="mb-6">
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-500">
            Price · {report.ticker} (OHLCV)
          </h2>
        </div>
        <PriceChart candles={candles} dark={dark} />
      </Card>

      <div className="mb-6 grid gap-6 md:grid-cols-3">
        <Card className="flex items-center justify-center">
          <RiskMeter level={report.risk_level} />
        </Card>
        <Card className="flex items-center justify-center">
          <Gauge value={sentimentVal} label="Social sentiment" sub="bear→bull" color="#a855f7" />
        </Card>
        <Card>
          <h3 className="mb-3 text-sm font-semibold text-slate-500">Why this call</h3>
          <ul className="space-y-1.5 text-sm">
            {ex.top_reasons.slice(0, 5).map((r, i) => (
              <li key={i} className="leading-snug">
                {r}
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <h2 className="mb-3 text-lg font-semibold">Agent panel</h2>
      <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {report.agent_results.map((a) => (
          <AgentCard key={a.agent} a={a} />
        ))}
      </div>

      <div className="mb-6 grid gap-6 lg:grid-cols-2">
        <Card>
          <h3 className="mb-3 text-sm font-semibold text-slate-500">
            Feature importance (SHAP-style)
          </h3>
          <ImportanceBars importances={ex.feature_importances} />
        </Card>
        <Card className="grid grid-cols-2 gap-4">
          <SignalList title="Positive signals" signals={ex.positive_signals} tone="pos" />
          <SignalList title="Negative signals" signals={ex.negative_signals} tone="neg" />
        </Card>
      </div>

      <p className="pb-8 text-center text-xs text-slate-400">{report.disclaimer}</p>
    </main>
  );
}
