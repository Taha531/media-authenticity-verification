"use client";
import { useEffect, useRef, useState } from "react";
import { motion } from "motion/react";
import { getProgress, type Progress } from "@/lib/api";

const STEPS = ["Uploading", "Detecting media type", "Running the model", "Building evidence"];
// Used only until the model reports real progress (image/audio models don't):
// eases toward 95% and reaches 100% when the result arrives.
const TAU_MS = 10_000;

export default function StepTracker({ jobId, done }: { jobId: string; done: boolean }) {
  const [pct, setPct] = useState(0);
  const [live, setLive] = useState<Progress | null>(null);
  const [elapsed, setElapsed] = useState(0);
  const liveRef = useRef<Progress | null>(null);   // latest poll, read by the ticker without restarting it

  // poll the backend for live progress
  useEffect(() => {
    if (!jobId) return;
    let stop = false;
    const poll = () =>
      getProgress(jobId)
        .then((p) => { if (!stop && p) { liveRef.current = p; setLive(p); } })
        .catch(() => { /* server busy or unreachable: keep the estimate */ });
    const id = setInterval(poll, 500);
    poll();
    return () => { stop = true; clearInterval(id); };
  }, [jobId]);

  // advance the bar, never backwards. Upload + routing ease toward 25%; once the model is
  // running, its reported fraction fills the rest of the bar, or a time estimate does when
  // it reports none. One timer for the whole run: each poll returns a new object, so
  // depending on `live` here restarted t0 every 500 ms and froze the estimate near 4%.
  useEffect(() => {
    const t0 = performance.now();
    let shownPct = 0;
    let modelAt: number | null = null;          // ms when the model started
    let base: number | null = null;             // bar position when the first fraction arrived
    let lastF: number | null = null, fAt = 0;   // last reported fraction and when it changed
    const id = setInterval(() => {
      const ms = performance.now() - t0;
      const lv = liveRef.current;
      // backend/app/analyze.py logs "Running <model name>" as it hands over to the model
      if (modelAt == null && lv?.lines.some((l) => l.msg.startsWith("Running "))) modelAt = ms;
      let target;
      if (lv?.fraction != null) {
        base ??= shownPct;
        if (lv.fraction !== lastF) { lastF = lv.fraction; fAt = ms; }
        let f = lv.fraction;
        // every-model mode prefixes "[i/n]": creep toward the end of model i's share of
        // the bar while a model that reports no progress of its own is running
        const seg = /^\[(\d+)\/(\d+)\]/.exec(lv.lines.at(-1)?.msg ?? "");
        if (seg) f += (Number(seg[1]) / Number(seg[2]) - f) * 0.9 * (1 - Math.exp(-(ms - fAt) / TAU_MS));
        target = base + (99 - base) * f;
      } else if (modelAt == null) {
        target = 25 * (1 - Math.exp(-ms / 2000));
      } else {
        target = 25 + 70 * (1 - Math.exp(-(ms - modelAt) / TAU_MS));
      }
      shownPct = Math.max(shownPct, Math.min(target, 99));
      setElapsed(ms);
      setPct(shownPct);
    }, 100);
    return () => clearInterval(id);
  }, []);

  const shown = done ? 100 : pct;
  const lines = live?.lines ?? [];
  const current = done ? "Done" : lines.length ? lines[lines.length - 1].msg : "Uploading the file";
  const seconds = live ? live.elapsed : elapsed / 1000;

  return (
    <div className="card p-5">
      <div className="mb-3 flex items-baseline justify-between gap-3">
        <span className="font-extrabold">{done ? "Done" : "Analysing"}</span>
        <span className="num text-2xl font-bold">{Math.floor(shown)}%</span>
      </div>
      <div className="mb-3 h-2.5 overflow-hidden rounded-full bg-surface-muted" role="progressbar"
           aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.floor(shown)} aria-label="Analysis progress">
        <motion.div className="h-full rounded-full bg-brand-orange" animate={{ width: `${shown}%` }}
                    transition={{ duration: done ? 0.5 : 0.2, ease: "linear" }} />
      </div>

      {/* what the backend is doing right now */}
      <p className="mb-5 flex items-center gap-2 text-sm" aria-live="polite">
        <span className="num shrink-0 text-xs text-ink-muted">{seconds.toFixed(1)} s</span>
        <span className="font-semibold">{current}</span>
        {!done && (
          <span className="inline-flex gap-0.5" aria-hidden="true">
            {[0, 1, 2].map((i) => (
              <motion.span key={i} className="h-1 w-1 rounded-full bg-brand-orange"
                           animate={{ opacity: [0.2, 1, 0.2] }}
                           transition={{ duration: 1, repeat: Infinity, delay: i * 0.2 }} />
            ))}
          </span>
        )}
      </p>

      <ol className="space-y-3">
        {STEPS.map((s, k) => {
          const fill = Math.min(Math.max((shown - k * 25) / 25, 0), 1) * 100;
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
                <div className={`h-full rounded-full transition-[width] duration-200 ${state === "done" ? "bg-verdict-real" : "bg-brand-orange"}`}
                     style={{ width: `${fill}%` }} />
              </div>
            </li>
          );
        })}
      </ol>

      {lines.length > 0 && (
        <details className="mt-4 rounded-lg border border-line p-3">
          <summary className="cursor-pointer text-sm font-semibold">Show details ({lines.length} steps)</summary>
          <ol className="num mt-2 max-h-48 space-y-0.5 overflow-y-auto text-xs text-ink-muted">
            {lines.map((l, i) => (
              <li key={i}><span className="inline-block w-14 text-right">{l.t.toFixed(1)} s</span>  {l.msg}</li>
            ))}
          </ol>
        </details>
      )}
      <p className="mt-3 text-xs text-ink-muted">
        {live?.fraction != null ? "Live progress reported by the model." : "Estimated progress."} Every step is also
        written to backend/logs/analysis.log.
      </p>
    </div>
  );
}
