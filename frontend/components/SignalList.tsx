import type { Signal } from "@/lib/types";

export default function SignalList({
  title,
  signals,
  tone,
}: {
  title: string;
  signals: Signal[];
  tone: "pos" | "neg";
}) {
  const border = tone === "pos" ? "border-emerald-500/40" : "border-rose-500/40";
  const heading = tone === "pos" ? "text-emerald-500" : "text-rose-500";
  return (
    <div>
      <h4 className={`mb-2 text-xs font-semibold uppercase tracking-wide ${heading}`}>
        {title}
      </h4>
      <ul className="space-y-2">
        {signals.length === 0 && <li className="text-xs text-slate-400">None</li>}
        {signals.map((s, i) => (
          <li key={i} className={`border-l-2 pl-2 ${border}`}>
            <div className="text-sm font-medium">{s.label}</div>
            <div className="text-xs text-slate-500 dark:text-slate-400">{s.detail}</div>
          </li>
        ))}
      </ul>
    </div>
  );
}
