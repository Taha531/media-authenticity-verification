"use client";
import { motion } from "motion/react";
import type { AIState } from "@/lib/api";

export default function AIExplanation({ state }: { state: AIState }) {
  if (state.status === "idle") return null;
  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="card relative overflow-hidden border-l-4 border-l-brand-teal p-6"
      aria-live="polite"
    >
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <span className="chip bg-brand-teal/10 text-brand-teal">✦ AI explanation</span>
        <h2 className="text-lg font-extrabold">What this result means</h2>
      </div>
      {state.status === "loading" && (
        <div className="space-y-2" aria-label="Writing explanation">
          {[100, 95, 88, 60].map((w, i) => (
            <motion.div
              key={i}
              className="h-3 rounded-full bg-surface-muted"
              style={{ width: `${w}%` }}
              animate={{ opacity: [0.4, 1, 0.4] }}
              transition={{ duration: 1.4, repeat: Infinity, delay: i * 0.15 }}
            />
          ))}
          <p className="pt-1 text-xs text-ink-muted">Writing a plain-language explanation…</p>
        </div>
      )}
      {state.status === "ok" && (
        <>
          <div className="space-y-3 leading-relaxed">
            {state.text.split(/\n\s*\n/).map((p, i) => <p key={i}>{p}</p>)}
          </div>
          <p className="mt-4 text-xs text-ink-muted">
            AI-generated plain-language summary ({state.model}). It may contain mistakes; the measurements
            in the tabs below are the evidence.
          </p>
        </>
      )}
      {state.status === "error" && (
        <p className="text-sm text-ink-muted">AI explanation unavailable: {state.message}</p>
      )}
    </motion.section>
  );
}
