"use client";
import { useEffect, useRef, useState } from "react";
import type { HeatmapPanel } from "@/lib/panels";
import { MAGMA_CSS, magma } from "@/lib/colormap";

export default function FrequencyTab({ panel }: { panel: HeatmapPanel }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const rows = panel.z.length;
  const cols = panel.z[0].length;
  const flat = panel.z.flat();
  const lo = Math.min(...flat);
  const hi = Math.max(...flat);
  const [hover, setHover] = useState<{ r: number; c: number; v: number } | null>(null);

  useEffect(() => {
    const cv = ref.current;
    const g = cv?.getContext("2d");
    if (!cv || !g) return;
    const img = g.createImageData(cols, rows);
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const [R, G, B] = magma(hi > lo ? (panel.z[r][c] - lo) / (hi - lo) : 0);
        const o = ((rows - 1 - r) * cols + c) * 4;   // row 0 (slowest) drawn at the bottom
        img.data[o] = R; img.data[o + 1] = G; img.data[o + 2] = B; img.data[o + 3] = 255;
      }
    }
    g.putImageData(img, 0, 0);
  }, [panel, rows, cols, lo, hi]);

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
            className="h-56 w-full cursor-crosshair rounded-lg [image-rendering:pixelated]"
          />
          <div className="mt-1 text-center text-xs text-ink-muted">{panel.x_label}</div>
        </div>
      </div>
      <p className="num min-h-5 text-sm" aria-live="polite">
        {hover
          ? `ring ${hover.c + 1}/${cols} · temporal bin ${hover.r + 1}/${rows} · value ${hover.v.toFixed(4)}`
          : <span className="font-sans text-ink-muted">Hover the map to read exact values.</span>}
      </p>
      <div>
        <div className="h-2.5 rounded-full" style={{ background: MAGMA_CSS }} aria-hidden="true" />
        <div className="num mt-1 flex justify-between text-xs text-ink-muted"><span>{lo.toFixed(3)}</span><span>{hi.toFixed(3)}</span></div>
      </div>
      {panel.caption && <p className="text-sm text-ink-muted">{panel.caption}</p>}
    </div>
  );
}
