"use client";
import { useState } from "react";
import { motion } from "motion/react";

export type ChartRow = { name: string; short: string; values: Record<string, number | null> };

const METRICS = [
  { key: "ROC-AUC", label: "ROC-AUC", better: "higher", max: 1 },
  { key: "Balanced Acc.", label: "Balanced accuracy", better: "higher", max: 1 },
  { key: "ECE", label: "ECE (calibration error)", better: "lower", max: null },
  { key: "Brier", label: "Brier score", better: "lower", max: null },
] as const;

export default function MetricChart({ rows }: { rows: ChartRow[] }) {
  const [metric, setMetric] = useState<(typeof METRICS)[number]["key"]>("ROC-AUC");
  const m = METRICS.find((x) => x.key === metric)!;
  const vals = rows.map((r) => r.values[metric]).filter((v): v is number => typeof v === "number");
  const top = m.max ?? Math.max(...vals, 1e-9) * 1.15;
  return (
    <div className="space-y-5">
      <div role="radiogroup" aria-label="Metric" className="flex flex-wrap gap-2">
        {METRICS.map((x) => (
          <button key={x.key} type="button" role="radio" aria-checked={x.key === metric}
                  onClick={() => setMetric(x.key)}
                  className={`chip focus-ring border px-3 py-1.5 ${x.key === metric
                    ? "border-brand-orange bg-brand-orange text-white" : "border-line text-ink-muted hover:text-ink"}`}>
            {x.label}
          </button>
        ))}
      </div>
      <ul className="space-y-3">
        {rows.map((r) => {
          const v = r.values[metric];
          return (
            <li key={r.name} className="grid grid-cols-[4.5rem_1fr_4rem] items-center gap-3" title={r.name}>
              <span className="text-sm font-bold">{r.short}</span>
              <span className="h-6 overflow-hidden rounded-md bg-surface-muted">
                {typeof v === "number" && (
                  <motion.span
                    className={`block h-full rounded-md ${r.short === "C3" ? "bg-brand-orange" : r.short === "B0" ? "bg-navy-900 dark:bg-brand-teal" : "bg-brand-teal/70"}`}
                    initial={{ width: 0 }}
                    animate={{ width: `${(v / top) * 100}%` }}
                    transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
                  />
                )}
              </span>
              <span className="num text-right text-sm">{typeof v === "number" ? v.toFixed(3) : "n/a"}</span>
            </li>
          );
        })}
      </ul>
      <p className="text-xs text-ink-muted">{m.better === "higher" ? "Higher is better." : "Lower is better."} Hover a bar for the full model name.</p>
    </div>
  );
}
