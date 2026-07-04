import Gauge from "@/components/Gauge";
import { RATING_STYLES, scoreColor } from "@/lib/format";
import type { ResearchReport } from "@/lib/types";

export default function VerdictBanner({ report }: { report: ResearchReport }) {
  const p = report.prediction;
  return (
    <div className="flex flex-wrap items-center justify-between gap-4">
      <div>
        <div className="text-sm text-slate-500">
          {report.company_name} · {report.ticker} · benchmark {report.benchmark}
        </div>
        <div className="mt-1 flex items-center gap-3">
          <span className={`rounded-lg px-3 py-1 text-lg font-bold ${RATING_STYLES[p.rating]}`}>
            {p.rating.replace("_", " ")}
          </span>
          <span className="text-sm text-slate-500">
            over {p.horizon_days} days · model {p.model_name}
          </span>
        </div>
      </div>
      <div className="flex gap-6">
        <Gauge value={p.outperform_probability} label="Outperform prob." sub="vs NIFTY" color="#6366f1" />
        <Gauge value={p.confidence} label="Confidence" sub="model" color="#0ea5e9" />
        <Gauge
          value={(report.composite_score + 1) / 2}
          label="Composite"
          sub="bear→bull"
          color={scoreColor(report.composite_score)}
        />
      </div>
    </div>
  );
}
