import { RISK_COLOR } from "@/lib/format";
import type { RiskLevel } from "@/lib/types";

const LEVELS: RiskLevel[] = ["LOW", "MEDIUM", "HIGH"];
const FILL = ["bg-emerald-500", "bg-amber-500", "bg-rose-500"];

export default function RiskMeter({ level }: { level: RiskLevel }) {
  const idx = LEVELS.indexOf(level);
  return (
    <div className="flex flex-col items-center">
      <div className="text-sm font-medium text-slate-500 dark:text-slate-400 mb-2">Risk level</div>
      <div className="flex gap-1.5">
        {LEVELS.map((l, i) => (
          <div
            key={l}
            className={`h-3 w-10 rounded-full ${
              i <= idx ? FILL[idx] : "bg-slate-200 dark:bg-slate-800"
            }`}
          />
        ))}
      </div>
      <div className={`mt-2 text-lg font-bold ${RISK_COLOR[level]}`}>{level}</div>
    </div>
  );
}
