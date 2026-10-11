"use client";
/* eslint-disable @next/next/no-img-element -- figures are served by the backend API */
import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { figureUrl } from "@/lib/api";
import { FIGURE_CAPTIONS } from "@/lib/content";

const caption = (f: string) => FIGURE_CAPTIONS[f] ?? f.replace(/\.png$/, "").replace(/_/g, " ");

export default function FigureGallery({ figures }: { figures: string[] }) {
  const [open, setOpen] = useState<string | null>(null);
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(null); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {figures.map((f) => (
          <motion.button key={f} type="button" whileHover={{ y: -4 }} onClick={() => setOpen(f)}
                         className="card focus-ring overflow-hidden text-left">
            <img src={figureUrl(f)} alt={caption(f)} loading="lazy" className="aspect-video w-full bg-white object-contain" />
            <span className="block px-4 py-3 text-sm font-semibold">{caption(f)}</span>
          </motion.button>
        ))}
      </div>
      <AnimatePresence>
        {open && (
          <motion.div
            role="dialog" aria-modal="true" aria-label={caption(open)}
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            onClick={() => setOpen(null)}
            className="fixed inset-0 z-[60] grid place-items-center bg-black/80 p-4"
          >
            <motion.figure initial={{ scale: 0.95 }} animate={{ scale: 1 }} exit={{ scale: 0.95 }}
                           onClick={(e) => e.stopPropagation()}
                           className="max-h-full w-full max-w-5xl overflow-auto rounded-xl bg-white p-3">
              <img src={figureUrl(open)} alt={caption(open)} className="w-full" />
              <figcaption className="flex items-center justify-between gap-3 px-1 pt-3 text-sm text-slate-700">
                <span className="font-semibold">{caption(open)}</span>
                <button type="button" autoFocus onClick={() => setOpen(null)} className="btn-ghost focus-ring text-slate-700">Close</button>
              </figcaption>
            </motion.figure>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
