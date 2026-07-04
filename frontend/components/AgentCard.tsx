import { DIR_COLOR, pct, scoreColor, signed } from "@/lib/format";
import { directionOf, type AgentResult } from "@/lib/types";

export default function AgentCard({ a }: { a: AgentResult }) {
  const dir = directionOf(a.score);
  const width = Math.abs(a.score) * 50;
  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
      <div className="flex items-center justify-between">
        <span className="font-semibold capitalize">{a.agent}</span>
        <span className={`text-xs font-bold ${DIR_COLOR[dir]}`}>{dir}</span>
      </div>
      <div className="mt-2 h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
        <div
          className="h-full rounded-full"
          style={{
            width: `${width}%`,
            marginLeft: a.score < 0 ? `${50 - width}%` : "50%",
            background: scoreColor(a.score),
          }}
        />
      </div>
      <div className="mt-1 flex justify-between text-xs text-slate-400">
        <span>score {signed(a.score)}</span>
        <span>conf {pct(a.confidence)}</span>
      </div>
      <p className="mt-2 text-xs text-slate-500 dark:text-slate-400 leading-snug">{a.summary}</p>
    </div>
  );
}
