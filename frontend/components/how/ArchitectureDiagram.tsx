"use client";
import { useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { BRANCHES } from "@/lib/content";

export default function ArchitectureDiagram() {
  const [sel, setSel] = useState(BRANCHES[0].id);
  const b = BRANCHES.find((x) => x.id === sel)!;
  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_22rem]">
      <div className="card p-5">
        <div className="mx-auto max-w-xl space-y-3 text-center">
          <div className="rounded-xl bg-navy-900 px-4 py-3 font-bold text-white">16 face frames from the video</div>
          <div className="text-ink-muted" aria-hidden="true">↓</div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-5" role="tablist" aria-label="Branches">
            {BRANCHES.map((x) => (
              <motion.button
                key={x.id}
                type="button"
                role="tab"
                aria-selected={x.id === sel}
                whileHover={{ y: -3 }}
                onClick={() => setSel(x.id)}
                className={`focus-ring rounded-xl border-2 px-2 py-3 text-sm font-bold transition ${
                  x.id === sel ? "border-brand-orange bg-brand-orange/10"
                  : x.active ? "border-line hover:border-brand-teal" : "border-dashed border-line text-ink-muted"}`}
              >
                {x.name}
                <span className="block text-[0.7rem] font-semibold text-ink-muted">{x.active ? x.sub : "off for uploads"}</span>
              </motion.button>
            ))}
          </div>
          <div className="text-ink-muted" aria-hidden="true">↓</div>
          <div className="rounded-xl border border-line px-4 py-2 text-sm font-semibold">
            Temporal encoder + attention pooling over frames
          </div>
          <div className="text-ink-muted" aria-hidden="true">↓</div>
          <div className="rounded-xl border border-line px-4 py-2 text-sm font-semibold">
            Learnable branch-attention gate (fusion)
          </div>
          <div className="text-ink-muted" aria-hidden="true">↓</div>
          <div className="rounded-xl bg-brand-orange px-4 py-3 font-bold text-white">Classifier → P(manipulated)</div>
        </div>
      </div>
      <AnimatePresence mode="wait">
        <motion.aside key={b.id} role="tabpanel" initial={{ opacity: 0, x: 12 }} animate={{ opacity: 1, x: 0 }}
                      exit={{ opacity: 0, x: -12 }} className="card space-y-3 p-6">
          <p className="text-xs font-extrabold uppercase tracking-widest text-brand-orange">{b.sub}</p>
          <h3 className="text-xl font-extrabold">{b.name} branch</h3>
          <p><strong>What it does:</strong> {b.what}</p>
          <p className="text-ink-muted"><strong className="text-ink">Why it is there:</strong> {b.why}</p>
        </motion.aside>
      </AnimatePresence>
    </div>
  );
}
