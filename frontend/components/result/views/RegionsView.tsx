"use client";
/* eslint-disable @next/next/no-img-element -- base64 frames from the API, not optimisable */
import { useState } from "react";
import type { Region, RegionsPanel } from "@/lib/panels";
import { diverging } from "@/lib/colormap";

const ORANGE: [number, number, number] = [234, 127, 38];

/** strength in [0,1] and css colour for one region */
function paint(r: Region, scale: "ratio" | "signed", maxAbs: number): { s: number; color: string } {
  if (scale === "ratio") {
    // concentration: 1.0x = average face region. Above average -> orange, stronger the higher.
    const s = Math.min(1, Math.max(0, Math.log2(Math.max(r.value, 1e-3)) / Math.log2(2)));
    return { s, color: `rgb(${ORANGE.join(" ")})` };
  }
  const t = r.value / (maxAbs || 1);
  const [R, G, B] = diverging(t);
  return { s: Math.abs(t), color: `rgb(${R} ${G} ${B})` };
}

export default function RegionsView({ panel, compact = false }: { panel: RegionsPanel; compact?: boolean }) {
  const scale = panel.scale ?? "signed";
  const maxAbs = Math.max(...panel.regions.map((r) => Math.abs(r.value)), 1e-9);
  const [hover, setHover] = useState<number | null>(null);
  const [showCam, setShowCam] = useState(false);
  const order = panel.regions.map((r, i) => ({ r, i })).sort((a, b) => b.r.value - a.r.value);
  const face = panel.regions.map((r, i) => ({ r, i })).filter((x) => !x.r.outside);
  const outside = panel.regions.map((r, i) => ({ r, i })).filter((x) => x.r.outside);
  const fmt = (v: number) => (scale === "ratio" ? `${v.toFixed(1)}x` : `${v > 0 ? "+" : ""}${v.toFixed(2)}`);

  const figure = (
    <figure className={`relative mx-auto aspect-square w-full overflow-hidden rounded-xl bg-black ${compact ? "max-w-[15rem]" : "max-w-md"}`}>
      <img src={`data:image/jpeg;base64,${panel.image}`} alt="Face crop with the analysed regions outlined"
           className="absolute inset-0 h-full w-full object-cover" />
      {panel.overlay && showCam && (
        <img src={`data:image/png;base64,${panel.overlay}`} alt="" aria-hidden="true"
             className="absolute inset-0 h-full w-full object-cover opacity-60" />
      )}
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="absolute inset-0 h-full w-full" aria-hidden="true">
        {outside.map(({ r, i }) => (
          <rect key={i} x={r.box[0] * 100} y={r.box[1] * 100} width={(r.box[2] - r.box[0]) * 100}
                height={(r.box[3] - r.box[1]) * 100} fill="none" stroke="white" strokeOpacity={hover === i ? 0.95 : 0.45}
                strokeDasharray="2 1.5" strokeWidth={hover === i ? 0.8 : 0.4} vectorEffect="non-scaling-stroke" />
        ))}
        {face.map(({ r, i }) => {
          const { s, color } = paint(r, scale, maxAbs);
          const on = hover === null || hover === i;
          return (
            <g key={i} onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}>
              <rect x={r.box[0] * 100} y={r.box[1] * 100} width={(r.box[2] - r.box[0]) * 100}
                    height={(r.box[3] - r.box[1]) * 100}
                    fill={color} fillOpacity={on ? 0.12 + 0.43 * s : 0.05}
                    stroke={s > 0.05 ? color : "white"} strokeOpacity={on ? 0.95 : 0.3}
                    strokeWidth={hover === i ? 2.5 : 1.5} vectorEffect="non-scaling-stroke" />
            </g>
          );
        })}
      </svg>
      {!compact && hover !== null && (
        <figcaption className="absolute inset-x-2 bottom-2 rounded-lg bg-black/70 px-3 py-2 text-xs text-white">
          <strong>{panel.regions[hover].label}</strong> · <span className="num">{fmt(panel.regions[hover].value)}</span>
          {panel.regions[hover].detail && <span className="block opacity-90">{panel.regions[hover].detail}</span>}
        </figcaption>
      )}
    </figure>
  );

  if (compact) return figure;

  return (
    <div className="space-y-5">
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
        {figure}
        <div className="space-y-4">
          <ul className="space-y-1.5" aria-label="Regions, strongest first">
            {order.map(({ r, i }) => {
              const { s, color } = paint(r, scale, maxAbs);
              return (
                <li key={i}>
                  <button type="button" onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}
                          onFocus={() => setHover(i)} onBlur={() => setHover(null)}
                          className={`focus-ring flex w-full items-center gap-3 rounded-lg px-2 py-1.5 text-left text-sm transition ${hover === i ? "bg-surface-muted" : ""}`}>
                    <span className="h-3.5 w-3.5 shrink-0 rounded-sm border"
                          style={{ background: r.outside ? "transparent" : color, opacity: r.outside ? 1 : 0.25 + 0.75 * s,
                                   borderColor: r.outside ? "var(--ink-muted)" : color, borderStyle: r.outside ? "dashed" : "solid" }} />
                    <span className="flex-1 font-semibold">{r.label}</span>
                    <span className="num">{fmt(r.value)}</span>
                  </button>
                </li>
              );
            })}
          </ul>
          {panel.overlay && (
            <label className="flex items-center gap-2 text-sm font-semibold">
              <input type="checkbox" checked={showCam} onChange={(e) => setShowCam(e.target.checked)} className="accent-brand-orange" />
              Show Grad-CAM heat underneath
            </label>
          )}
          {scale === "ratio" ? (
            <p className="text-xs text-ink-muted">
              Orange strength = how much more evidence per pixel the region holds than an average face region
              (1.0x = average, 2.0x and above = full colour). Dashed box: the face; outside it is hair, ears and background.
            </p>
          ) : (
            <p className="text-xs text-ink-muted">Red = pushed towards FAKE, blue = towards REAL. Dashed box: the face.</p>
          )}
        </div>
      </div>
      {panel.value_label && <p className="text-xs text-ink-muted">Value: {panel.value_label}.</p>}
    </div>
  );
}
