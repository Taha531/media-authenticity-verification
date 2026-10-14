"use client";
import { useState } from "react";
import { motion } from "motion/react";
import { isAnomalous, type MeasurementItem, type MeasurementsPanel } from "@/lib/panels";

function Bar({ it }: { it: MeasurementItem }) {
  if (it.p5 === null || it.p95 === null) {
    return <span className="text-xs text-ink-muted">no reference range</span>;
  }
  const lo = Math.min(it.p5, it.value);
  const hi = Math.max(it.p95, it.value);
  const pad = (hi - lo) * 0.15 || Math.abs(hi) * 0.1 || 1;
  const a = lo - pad;
  const b = hi + pad;
  const x = (v: number) => ((v - a) / (b - a)) * 100;
  const bad = isAnomalous(it);
  return (
    <div className="relative h-3 w-full rounded-full bg-surface-muted" aria-hidden="true">
      <div className="absolute inset-y-0 rounded-full bg-brand-teal/30"
           style={{ left: `${x(it.p5)}%`, width: `${x(it.p95) - x(it.p5)}%` }} />
      <motion.div
        className={`absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white ${
          bad ? "bg-verdict-fake shadow-[0_0_12px_rgba(226,31,37,0.8)]" : "bg-navy-900 dark:bg-white"}`}
        initial={{ left: "50%" }}
        animate={{ left: `${x(it.value)}%` }}
        transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
      />
    </div>
  );
}

export default function MeasurementsTab({ panel }: { panel: MeasurementsPanel }) {
  const [open, setOpen] = useState<string | null>(null);
  const items = [...panel.items].sort((p, q) => Number(isAnomalous(q)) - Number(isAnomalous(p)));
  const flagged = items.filter(isAnomalous).length;
  return (
    <div className="space-y-5">
      <p className="text-sm">
        <strong className={flagged ? "text-verdict-fake" : "text-verdict-real"}>{flagged} of {items.length}</strong>{" "}
        measurements fall outside the 5th–95th percentile range of {panel.reference_label ?? "real training videos"} (the shaded band).
      </p>
      <ul className="divide-y divide-line">
        {items.map((it) => {
          const bad = isAnomalous(it);
          const hasInfo = !!(it.meaning || it.why);
          return (
            <li key={it.name} className="py-3">
              <button
                type="button"
                onClick={() => hasInfo && setOpen(open === it.name ? null : it.name)}
                aria-expanded={hasInfo ? open === it.name : undefined}
                className={`focus-ring grid w-full grid-cols-1 items-center gap-2 rounded-lg text-left sm:grid-cols-[12rem_1fr_7rem] ${hasInfo ? "cursor-pointer" : "cursor-default"}`}
              >
                <span className="flex items-center gap-2 font-semibold">
                  <span className="num truncate text-sm">{it.name}</span>
                  {bad && <span className="chip bg-verdict-fake/10 text-verdict-fake">ANOMALOUS</span>}
                </span>
                <Bar it={it} />
                <span className="num text-right text-sm">
                  {it.value.toFixed(4)}
                  {it.percentile !== null && <span className="block text-xs text-ink-muted">{it.percentile.toFixed(0)}th pct</span>}
                </span>
              </button>
              {open === it.name && (
                <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }}
                            className="mt-2 rounded-lg bg-surface-muted p-3 text-sm">
                  {it.meaning && <p><strong>Measures:</strong> {it.meaning}.</p>}
                  {it.why && <p className="mt-1"><strong>Why it matters:</strong> {it.why}.</p>}
                </motion.div>
              )}
            </li>
          );
        })}
      </ul>
      {panel.caption && <p className="text-sm text-ink-muted">{panel.caption}</p>}
    </div>
  );
}
