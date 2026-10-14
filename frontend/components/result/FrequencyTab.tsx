"use client";
import { useEffect, useRef, useState } from "react";
import type { HeatmapPanel } from "@/lib/panels";
import { DIVERGING_CSS, MAGMA_CSS, diverging, magma } from "@/lib/colormap";

export default function FrequencyTab({ panel, compact = false }: { panel: HeatmapPanel; compact?: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const rows = panel.z.length;
  const cols = panel.z[0].length;
  const flat = panel.z.flat();
  const div = panel.colormap === "diverging";
  const amax = Math.max(...flat.map(Math.abs), 1e-9);
  const lo = div ? -amax : Math.min(...flat);
  const hi = div ? amax : Math.max(...flat);
  const [hover, setHover] = useState<{ r: number; c: number; v: number } | null>(null);

  useEffect(() => {
    const cv = ref.current;
    const g = cv?.getContext("2d");
    if (!cv || !g) return;
    const img = g.createImageData(cols, rows);
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const v = panel.z[r][c];
        const [R, G, B] = div ? diverging(v / amax) : magma(hi > lo ? (v - lo) / (hi - lo) : 0);
        const o = ((rows - 1 - r) * cols + c) * 4;   // row 0 (slowest) drawn at the bottom
        img.data[o] = R; img.data[o + 1] = G; img.data[o + 2] = B; img.data[o + 3] = 255;
      }
    }
    g.putImageData(img, 0, 0);
  }, [panel, rows, cols, lo, hi, div, amax]);

  function onMove(e: React.PointerEvent<HTMLCanvasElement>) {
    const b = e.currentTarget.getBoundingClientRect();
    const c = Math.min(cols - 1, Math.max(0, Math.floor(((e.clientX - b.left) / b.width) * cols)));
    const fromTop = Math.min(rows - 1, Math.max(0, Math.floor(((e.clientY - b.top) / b.height) * rows)));
    const r = rows - 1 - fromTop;
    setHover({ r, c, v: panel.z[r][c] });
  }

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        {panel.y_ticks && panel.y_ticks.length === rows && (
          <div className="num flex h-56 flex-col-reverse justify-around text-right text-[10px] text-ink-muted">
            {panel.y_ticks.map((t) => <span key={t}>{t}</span>)}
          </div>
        )}
        <div className="flex w-5 items-center justify-center">
          <span className="whitespace-nowrap text-xs text-ink-muted [writing-mode:vertical-rl] rotate-180">{panel.y_label}</span>
        </div>
        <div className="min-w-0 flex-1">
          <canvas
            ref={ref}
            width={cols}
            height={rows}
            onPointerMove={onMove}
            onPointerLeave={() => setHover(null)}
            role="img"
            aria-label={`${panel.title}: ${rows} by ${cols} heatmap`}
            className={`${compact ? "h-36" : "h-56"} w-full cursor-crosshair rounded-lg [image-rendering:pixelated]`}
          />
          {panel.x_ticks && panel.x_ticks.length === cols && (
            <div className="num mt-1 grid text-center text-[10px] text-ink-muted" style={{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }}>
              {panel.x_ticks.map((t) => <span key={t} className="truncate">{t}</span>)}
            </div>
          )}
          <div className="mt-1 text-center text-xs text-ink-muted">{panel.x_label}</div>
        </div>
      </div>
      <p className="num min-h-5 text-sm" aria-live="polite">
        {hover
          ? `${panel.x_ticks?.[hover.c] ?? `${panel.x_name ?? "ring"} ${hover.c + 1}/${cols}`} · ${
              panel.y_ticks?.[hover.r] ?? `${panel.y_name ?? "temporal bin"} ${hover.r + 1}/${rows}`} · ${
              panel.value_name ?? "value"} ${div && hover.v > 0 ? "+" : ""}${hover.v.toFixed(div ? 3 : 4)}${
              div ? (hover.v >= 0 ? " (towards FAKE)" : " (towards REAL)") : ""}`
          : <span className="font-sans text-ink-muted">Hover the map to read exact values.</span>}
      </p>
      <div>
        <div className="h-2.5 rounded-full" style={{ background: div ? DIVERGING_CSS : MAGMA_CSS }} aria-hidden="true" />
        <div className="num mt-1 flex justify-between text-xs text-ink-muted">
          <span>{lo.toFixed(3)}{div && <span className="font-sans"> towards REAL</span>}</span>
          {div && <span>0</span>}
          <span>{div && <span className="font-sans">towards FAKE </span>}{hi.toFixed(3)}</span>
        </div>
      </div>
      {panel.caption && <p className="text-sm text-ink-muted">{panel.caption}</p>}
    </div>
  );
}
