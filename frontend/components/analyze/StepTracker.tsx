"use client";
import { useEffect, useState } from "react";
import { motion } from "motion/react";

const STEPS = ["Uploading", "Detecting media type", "Running the model", "Building evidence"];

export default function StepTracker({ done }: { done: boolean }) {
  const [i, setI] = useState(0);
  useEffect(() => {
    if (done) return;
    // The backend sends no progress events: advance on a timer and hold on the last step.
    const t = setInterval(() => setI((x) => Math.min(x + 1, STEPS.length - 1)), 2500);
    return () => clearInterval(t);
  }, [done]);
  const current = done ? STEPS.length : i;

  return (
    <div className="card p-5">
      <ol className="space-y-3">
        {STEPS.map((s, k) => {
          const state = k < current ? "done" : k === current ? "active" : "todo";
          return (
            <li key={s} className="flex items-center gap-3">
              <span className={`grid h-7 w-7 place-items-center rounded-full text-xs font-bold
                ${state === "done" ? "bg-verdict-real text-white" : state === "active" ? "bg-brand-orange text-white" : "bg-surface-muted text-ink-muted"}`}>
                {state === "done" ? "✓" : k + 1}
              </span>
              <span className={state === "todo" ? "text-ink-muted" : "font-semibold"}>{s}</span>
              {state === "active" && (
                <motion.span
                  className="ml-auto h-1.5 w-16 overflow-hidden rounded-full bg-surface-muted"
                  aria-hidden="true"
                >
                  <motion.span
                    className="block h-full w-1/2 rounded-full bg-brand-orange"
                    animate={{ x: ["-100%", "200%"] }}
                    transition={{ duration: 1.2, repeat: Infinity, ease: "easeInOut" }}
                  />
                </motion.span>
              )}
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
