import { pct } from "@/lib/format";

interface GaugeProps {
  value: number; // 0..1
  label: string;
  sub?: string;
  color: string;
  size?: number;
}

export default function Gauge({ value, label, sub, color, size = 140 }: GaugeProps) {
  const r = 52;
  const c = 2 * Math.PI * r;
  const clamped = Math.max(0, Math.min(1, value));
  const offset = c * (1 - clamped);
  return (
    <div className="flex flex-col items-center">
      <svg width={size} height={size} viewBox="0 0 140 140">
        <circle
          cx="70"
          cy="70"
          r={r}
          fill="none"
          className="text-slate-200 dark:text-slate-800"
          stroke="currentColor"
          strokeWidth="12"
        />
        <circle
          cx="70"
          cy="70"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="12"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={offset}
          transform="rotate(-90 70 70)"
        />
        <text
          x="70"
          y="66"
          textAnchor="middle"
          className="fill-slate-900 dark:fill-white"
          fontSize="26"
          fontWeight="700"
        >
          {pct(value)}
        </text>
        {sub && (
          <text x="70" y="88" textAnchor="middle" className="fill-slate-400" fontSize="11">
            {sub}
          </text>
        )}
      </svg>
      <div className="mt-1 text-sm font-medium text-slate-500 dark:text-slate-400">{label}</div>
    </div>
  );
}
