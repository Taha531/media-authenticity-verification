"use client";
/* eslint-disable @next/next/no-img-element -- base64 frames from the API, not optimisable */
import { useEffect, useState } from "react";
import type { FramesPanel } from "@/lib/panels";
import { DIVERGING_CSS, MAGMA_CSS } from "@/lib/colormap";

export default function HeatmapTab({ panel }: { panel: FramesPanel }) {
  const frames = panel.frames;
  // open on the frame with the strongest heat
  const [i, setI] = useState(() =>
    frames.reduce((best, f, k) => (f.intensity > frames[best].intensity ? k : best), 0));
  const [opacity, setOpacity] = useState(0.65);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    if (!playing) return;
    const t = setInterval(() => setI((x) => (x + 1) % frames.length), 250);
    return () => clearInterval(t);
  }, [playing, frames.length]);

  const f = frames[i];
  const maxIntensity = Math.max(...frames.map((x) => Math.abs(x.intensity)), 1e-9);
  const div = panel.colormap === "diverging";
  const legend = panel.legend ?? ["low influence", "high influence"];
  const hasScore = frames.some((x) => typeof x.score === "number");
  const maxScore = Math.max(...frames.map((x) => Math.abs(x.score ?? 0)), 1e-9);
  const single = frames.length === 1;
  const step = (d: number) => { setPlaying(false); setI((x) => (x + d + frames.length) % frames.length); };

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_17rem]">
        <figure className="relative mx-auto aspect-square w-full max-w-md overflow-hidden rounded-xl bg-black">
          <img src={`data:image/jpeg;base64,${f.image}`} alt={single ? "Analysed image" : `Face crop, frame ${i + 1} of ${frames.length}`}
               className="absolute inset-0 h-full w-full object-cover" />
          <img src={`data:image/png;base64,${f.overlay}`} alt="" aria-hidden="true"
               className="absolute inset-0 h-full w-full object-cover transition-opacity duration-150"
               style={{ opacity }} />
          <figcaption className="num chip absolute left-2 top-2 bg-black/60 text-white">
            {single ? "image as the model saw it" : <>frame {i + 1}/{frames.length}{f.t !== null ? ` · ${f.t.toFixed(2)} s` : ""}</>}
          </figcaption>
        </figure>

        <div className="space-y-5">
          {!single && <div className="flex items-center gap-2">
            <button type="button" className="btn-ghost focus-ring px-3" onClick={() => step(-1)} aria-label="Previous frame">‹</button>
            <button type="button" className="btn-secondary focus-ring flex-1" onClick={() => setPlaying((p) => !p)}>
              {playing ? "Pause" : "Play"}
            </button>
            <button type="button" className="btn-ghost focus-ring px-3" onClick={() => step(1)} aria-label="Next frame">›</button>
          </div>}
          <label className="block text-sm font-semibold">
            Overlay opacity <span className="num text-ink-muted">{Math.round(opacity * 100)}%</span>
            <input type="range" min={0} max={1} step={0.05} value={opacity}
                   onChange={(e) => setOpacity(Number(e.target.value))}
                   className="mt-2 w-full accent-brand-orange" />
          </label>
          <div className="text-sm">
            <div className="font-semibold">{single ? "Strongest square" : "Heat on this frame"}</div>
            <div className="num text-2xl font-bold">
              {panel.intensity_label ? f.intensity.toFixed(2) : `${(f.intensity * 100).toFixed(1)}%`}
            </div>
            <div className="text-xs text-ink-muted">{panel.intensity_label ?? "mean Grad-CAM value; frames share one scale"}</div>
          </div>
          {hasScore && typeof f.score === "number" && (
            <div className="text-sm">
              <div className="font-semibold">This frame&rsquo;s push on the verdict</div>
              <div className={`num text-2xl font-bold ${f.score >= 0 ? "text-evid-fake" : "text-evid-real"}`}>
                {f.score > 0 ? "+" : ""}{f.score.toFixed(2)}
              </div>
              <div className="text-xs text-ink-muted">
                {f.score >= 0 ? "towards FAKE" : "towards REAL"}: measured by replacing this frame with its neighbour and re-scoring
              </div>
            </div>
          )}
          <div>
            <div className="h-2.5 rounded-full" style={{ background: div ? DIVERGING_CSS : MAGMA_CSS }} aria-hidden="true" />
            <div className="mt-1 flex justify-between text-xs text-ink-muted"><span>{legend[0]}</span><span>{legend[1]}</span></div>
          </div>
        </div>
      </div>

      {!single && <div className="flex gap-2 overflow-x-auto pb-2" role="listbox" aria-label="Frames">
        {frames.map((fr, k) => (
          <button
            key={k}
            type="button"
            role="option"
            aria-selected={k === i}
            onClick={() => { setPlaying(false); setI(k); }}
            className={`focus-ring relative shrink-0 overflow-hidden rounded-lg border-2 transition ${
              k === i ? "border-brand-orange" : "border-transparent opacity-70 hover:opacity-100"}`}
          >
            <span className="relative block h-16 w-16">
              <img src={`data:image/jpeg;base64,${fr.image}`} alt="" className="absolute inset-0 h-full w-full object-cover" />
              <img src={`data:image/png;base64,${fr.overlay}`} alt="" className="absolute inset-0 h-full w-full object-cover opacity-60" />
            </span>
            <span className="block h-1 bg-surface-muted">
              <span className="block h-full bg-brand-orange" style={{ width: `${(Math.abs(fr.intensity) / maxIntensity) * 100}%` }} />
            </span>
            {hasScore && typeof fr.score === "number" && (
              <span className="relative block h-1.5 bg-surface-muted" title={`push ${fr.score.toFixed(2)}`}>
                <span className={`absolute inset-y-0 ${fr.score >= 0 ? "left-1/2 bg-evid-fake" : "right-1/2 bg-evid-real"}`}
                      style={{ width: `${(Math.abs(fr.score) / maxScore) * 50}%` }} />
              </span>
            )}
            <span className="sr-only">Frame {k + 1}</span>
          </button>
        ))}
      </div>}
      {!single && hasScore && (
        <p className="text-xs text-ink-muted">
          Under each thumbnail: orange = Grad-CAM heat; the second bar = that frame&rsquo;s measured push
          (<span className="text-evid-fake">right/red towards FAKE</span>, <span className="text-evid-real">left/blue towards REAL</span>).
        </p>
      )}
      {panel.caption && <p className="text-sm text-ink-muted">{panel.caption}</p>}
    </div>
  );
}
