"use client";

interface Props {
  ticker: string;
  horizon: number;
  loading: boolean;
  onTicker: (v: string) => void;
  onHorizon: (v: number) => void;
  onAnalyze: () => void;
}

export default function Controls({
  ticker,
  horizon,
  loading,
  onTicker,
  onHorizon,
  onAnalyze,
}: Props) {
  return (
    <div className="flex flex-wrap items-end gap-3">
      <div>
        <label className="mb-1 block text-xs text-slate-500">Ticker (NSE)</label>
        <input
          value={ticker}
          onChange={(e) => onTicker(e.target.value.toUpperCase())}
          onKeyDown={(e) => e.key === "Enter" && onAnalyze()}
          placeholder="TCS"
          className="w-40 rounded-lg border border-slate-300 bg-transparent px-3 py-2 font-mono dark:border-slate-700"
        />
      </div>
      <div>
        <label className="mb-1 block text-xs text-slate-500">Horizon</label>
        <select
          value={horizon}
          onChange={(e) => onHorizon(Number(e.target.value))}
          className="rounded-lg border border-slate-300 bg-transparent px-3 py-2 dark:border-slate-700 dark:bg-slate-900"
        >
          <option value={30}>30 days</option>
          <option value={60}>60 days</option>
          <option value={90}>90 days</option>
        </select>
      </div>
      <button
        onClick={onAnalyze}
        disabled={loading}
        className="flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2 font-medium text-white hover:bg-indigo-500 disabled:opacity-60"
      >
        {loading && (
          <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
        )}
        {loading ? "Analyzing…" : "Analyze"}
      </button>
    </div>
  );
}
