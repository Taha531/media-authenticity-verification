"use client";
import { useState } from "react";
import { motion } from "motion/react";
import type { BarsPanel } from "@/lib/panels";

/** Signed horizontal bars around a zero line: right/red = towards FAKE, left/blue = towards REAL.
 *  Direction is also written in words on every row, so it never rests on colour alone. */
export default function BarsView({ panel, compact = false, limit }: { panel: BarsPanel; compact?: boolean; limit?: number }) {
  const items = limit ? panel.items.slice(0, limit) : panel.items;
  const signed = panel.signed !== false;
  const max = Math.max(...items.map((i) => Math.abs(i.value)), 1e-9);
  const [open, setOpen] = useState<number | null>(null);

  return (
    <div className="space-y-4">
      {!compact && signed && (
        <div className="flex justify-between text-xs font-semibold text-ink-muted" aria-hidden="true">
          <span className="text-evid-real">← towards REAL</span>
          <span className="text-evid-fake">towards FAKE →</span>
        </div>
      )}
      <ul className="space-y-2.5">
        {items.map((it, k) => {
          const w = (Math.abs(it.value) / max) * (signed ? 50 : 100);
          const pos = it.value >= 0;
          const dir = signed ? (pos ? "towards FAKE" : "towards REAL") : "";
          return (
            <li key={`${it.label}-${k}`}>
              <button
                type="button"
                onClick={() => it.detail && setOpen(open === k ? null : k)}
                aria-expanded={it.detail ? open === k : undefined}
                className={`focus-ring grid w-full items-center gap-x-3 gap-y-1 rounded-lg text-left ${
                  compact ? "grid-cols-1" : "grid-cols-1 sm:grid-cols-[minmax(0,15rem)_1fr_6.5rem]"}`}
                title={it.detail}
              >
                <span className={`font-semibold ${compact ? "text-xs" : "truncate text-sm"}`}>{it.label}</span>
                <span className="relative block h-3.5 w-full rounded-sm bg-surface-muted" aria-hidden="true">
                  {signed && <span className="absolute inset-y-[-3px] left-1/2 w-px bg-ink-muted/50" />}
                  <motion.span
                    className={`absolute inset-y-0 ${pos ? "rounded-r" : "rounded-l"} ${pos ? "bg-evid-fake" : "bg-evid-real"}`}
                    style={signed ? (pos ? { left: "50%" } : { right: "50%" }) : { left: 0 }}
                    initial={{ width: 0 }}
                    animate={{ width: `${w}%` }}
                    transition={{ duration: 0.7, delay: k * 0.05, ease: [0.22, 1, 0.36, 1] }}
                  />
                </span>
                {!compact && (
                  <span className="num text-right text-sm">
                    {signed && it.value > 0 ? "+" : ""}{it.value.toFixed(2)}
                    {dir && <span className="block font-sans text-xs text-ink-muted">{dir}</span>}
                  </span>
                )}
              </button>
              {!compact && open === k && it.detail && (
                <motion.p initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }}
                          className="mt-2 rounded-lg bg-surface-muted p-3 text-sm">{it.detail}</motion.p>
              )}
            </li>
          );
        })}
      </ul>
      {!compact && panel.value_label && <p className="text-xs text-ink-muted">Units: {panel.value_label}. Click a row for details.</p>}
    </div>
  );
}
