"use client";
import { motion } from "motion/react";
import type { AnalyzeAll, AnalyzeSuccess } from "@/lib/api";
import { VERDICT_STYLE } from "@/lib/result";

/** The fused verdict in the shape ResultHeader (gauge, PDF) already understands. */
export function fusionAsResult(r: AnalyzeAll): AnalyzeSuccess {
  const f = r.fusion;
  return {
    media_type: r.media_type,
    model: `Fusion of ${f.answered} model${f.answered === 1 ? "" : "s"} (majority vote)`,
    decision: f.decision,
    score: f.score,
    explanation: f.explanation,
    details: f.p_fake != null ? { p_fake: f.p_fake } : {},
  };
}

export default function ModelComparison({ result }: { result: AnalyzeAll }) {
  const { models, fusion } = result;
  return (
    <motion.section initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} className="card p-6">
      <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-xl font-extrabold">Every model on this file</h2>
        <p className="text-sm text-ink-muted">
          {(["FAKE", "REAL", "UNCERTAIN"] as const).filter((d) => fusion.votes[d]).map((d) => (
            <span key={d} className="mr-3"><span className={`font-bold ${VERDICT_STYLE[d].text}`}>{fusion.votes[d]}</span> {d}</span>
          ))}
          {fusion.total > fusion.answered && <span>{fusion.total - fusion.answered} failed</span>}
        </p>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-left text-ink-muted">
            <tr>
              <th className="py-2 pr-4">Model</th>
              <th className="pr-4">Verdict</th>
              <th className="pr-4">P(manipulated)</th>
              <th className="text-right">Time</th>
            </tr>
          </thead>
          <tbody>
            {models.map((m) => (
              <tr key={m.id} className="border-t border-line align-top">
                <td className="py-3 pr-4">
                  <span className="font-semibold">{m.name}</span>
                  {m.is_default && <span className="chip ml-2 bg-surface-muted text-xs text-ink-muted">default</span>}
                  {m.error && <p className="mt-1 text-xs text-ink-muted">Failed: {m.error.slice(0, 200)}</p>}
                </td>
                <td className="py-3 pr-4">
                  {m.decision
                    ? <span className={`chip ${VERDICT_STYLE[m.decision].bg} text-white`}>{m.decision}</span>
                    : <span className="text-ink-muted">no verdict</span>}
                </td>
                <td className="py-3 pr-4">
                  {m.p_fake != null ? (
                    <div className="flex items-center gap-2">
                      <div className="h-2 w-24 overflow-hidden rounded-full bg-surface-muted" aria-hidden="true">
                        <div className="h-full rounded-full bg-brand-orange" style={{ width: `${m.p_fake * 100}%` }} />
                      </div>
                      <span className="num">{m.p_fake.toFixed(2)}</span>
                    </div>
                  ) : <span className="text-ink-muted">–</span>}
                </td>
                <td className="num py-3 text-right text-ink-muted">{m.seconds.toFixed(1)} s</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-4 text-xs text-ink-muted">
        Each model applies its own thresholds; the fusion counts one vote per model and needs a majority
        for FAKE or REAL. Probabilities come from different models and are not on one scale, so they are
        shown for comparison only.
      </p>
    </motion.section>
  );
}
