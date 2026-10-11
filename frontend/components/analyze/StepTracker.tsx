"use client";
import { useEffect, useState } from "react";
import { motion } from "motion/react";

const STEPS = ["Uploading", "Detecting media type", "Running the model", "Building evidence"];
// The backend sends no progress events, so progress is estimated from elapsed
// time: it eases toward 95% and only reaches 100% when the result arrives.
const TAU_MS = 10_000;

export default function StepTracker({ done }: { done: boolean }) {
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    const t0 = performance.now();
    const id = setInterval(() => setElapsed(performance.now() - t0), 100);
    return () => clearInterval(id);
  }, []);
  const pct = done ? 100 : 95 * (1 - Math.exp(-elapsed / TAU_MS));

  return (
    <div className="card p-5">
      <div className="mb-3 flex items-baseline justify-between">
        <span className="font-extrabold">{done ? "Done" : "Analysing…"}</span>
        <span className="num text-2xl font-bold">{Math.floor(pct)}%</span>
      </div>
      <div className="mb-5 h-2.5 overflow-hidden rounded-full bg-surface-muted" role="progressbar"
           aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.floor(pct)} aria-label="Analysis progress">
        <motion.div
          className="h-full rounded-full bg-brand-orange"
          animate={{ width: `${pct}%` }}
          transition={{ duration: done ? 0.5 : 0.1, ease: "linear" }}
        />
      </div>
      <ol className="space-y-3">
        {STEPS.map((s, k) => {
          // each step owns a quarter of the overall bar
          const fill = Math.min(Math.max((pct - k * 25) / 25, 0), 1) * 100;
          const state = fill >= 100 ? "done" : fill > 0 ? "active" : "todo";
          return (
            <li key={s}>
              <div className="flex items-center gap-3">
                <span className={`grid h-7 w-7 shrink-0 place-items-center rounded-full text-xs font-bold ${
                  state === "done" ? "bg-verdict-real text-white"
                  : state === "active" ? "bg-brand-orange text-white" : "bg-surface-muted text-ink-muted"}`}>
                  {state === "done" ? "✓" : k + 1}
                </span>
                <span className={state === "todo" ? "text-ink-muted" : "font-semibold"}>{s}</span>
                <span className="num ml-auto text-xs text-ink-muted">{Math.floor(fill)}%</span>
              </div>
              <div className="ml-10 mt-1.5 h-1.5 overflow-hidden rounded-full bg-surface-muted">
                <div
                  className={`h-full rounded-full transition-[width] duration-100 ${state === "done" ? "bg-verdict-real" : "bg-brand-orange"}`}
                  style={{ width: `${fill}%` }}
                />
              </div>
            </li>
          );
        })}
      </ol>
      <p className="mt-4 text-xs text-ink-muted">
        Estimated progress. Video analysis on CPU usually takes 10–30 seconds.
      </p>
    </div>
  );
}
