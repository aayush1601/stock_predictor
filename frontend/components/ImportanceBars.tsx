import { signed } from "@/lib/format";

export default function ImportanceBars({
  importances,
}: {
  importances: Record<string, number>;
}) {
  const entries = Object.entries(importances).sort(
    (a, b) => Math.abs(b[1]) - Math.abs(a[1]),
  );
  const max = Math.max(...entries.map(([, v]) => Math.abs(v)), 0.001);
  return (
    <div className="space-y-2">
      {entries.map(([k, v]) => {
        const width = (Math.abs(v) / max) * 50;
        return (
          <div key={k} className="flex items-center gap-2 text-xs">
            <div className="w-28 shrink-0 text-right text-slate-500 dark:text-slate-400">
              {k.replace("_score", "")}
            </div>
            <div className="relative h-4 flex-1 rounded bg-slate-100 dark:bg-slate-800">
              <div className="absolute bottom-0 left-1/2 top-0 w-px bg-slate-300 dark:bg-slate-600" />
              <div
                className="absolute bottom-0 top-0 rounded"
                style={{
                  width: `${width}%`,
                  left: v < 0 ? `${50 - width}%` : "50%",
                  background: v >= 0 ? "#10b981" : "#f43f5e",
                }}
              />
            </div>
            <div className="w-12 tabular-nums text-slate-500">{signed(v)}</div>
          </div>
        );
      })}
    </div>
  );
}
