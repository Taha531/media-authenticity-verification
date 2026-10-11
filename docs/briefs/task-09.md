# Copilot brief 9 of 12: Result tabs, part 2 — Heatmap, Frequency evidence, Measurements, Explanation

You are implementing one task of a larger plan in this repository (branch `feat/media-auth-app`). Do exactly this task, nothing from other tasks. Follow every step in order, run every command shown, and do not skip the tests. If a step's expected output does not match, stop and report what you saw instead of improvising.

Full context, if needed: `docs/specs/2026-10-11-ui-redesign-and-evidence-panels-design.md` and `docs/superpowers/plans/2026-10-11-ui-redesign-and-evidence-panels.md`.

## Global Constraints

- **Honesty rule:** never show a fabricated verdict, number or explanation. Missing evidence is shown as missing (omitted panel + note), never filled with placeholder values.
- Grad-CAM must always be captioned as "which regions drove the spatial branch's score", never "where the fake is".
- The models page states plainly that the proposed C3 scores lower ROC-AUC than the B0 baseline.
- **Next.js 16 is newer than your training data.** Before writing frontend code, read the relevant guide in `frontend/node_modules/next/dist/docs/` (see `frontend/AGENTS.md`). Use the App Router only.
- Tailwind CSS **v4** (CSS-first config in `app/globals.css`, no `tailwind.config.js`).
- The only new npm dependency allowed is `motion@13.5.1` (exact). No chart library, no UI kit, no icon package (inline SVG only).
- The only new Python dependencies allowed: none (numpy, Pillow, torch, opencv already installed).
- Colours: navy `#0E1F58` / `#112444`, orange `#EA7F26`, teal `#2D80A6`, REAL `#2B7A78`, FAKE `#E21F25`, UNCERTAIN `#D97706`.
- Fonts: Nunito Sans (text), JetBrains Mono (numbers), via `next/font/google`.
- Every animation honours `prefers-reduced-motion`.
- Layout works at 360px phone width with a 16px side gutter and no horizontal page scroll.
- `localStorage` access is always wrapped in try/catch.
- Python files are read/written with `encoding="utf-8"`.
- Run backend tests with: `cd backend && .venv/Scripts/python.exe -m pytest -q` (all must pass; 25 passed / 1 skipped before this plan).
- Run frontend checks with: `cd frontend && npm run lint && npm run build` (both must pass).
- Commit at the end of every task on branch `feat/media-auth-app`. Every commit message ends with a blank line and `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.


---

### Task 9: Result tabs, part 2 — Heatmap, Frequency evidence, Measurements, Explanation

**Files:**
- Create: `frontend/lib/colormap.ts`
- Create: `frontend/components/result/HeatmapTab.tsx`, `FrequencyTab.tsx`, `MeasurementsTab.tsx`, `ExplanationTab.tsx`
- Modify: `frontend/components/result/ResultTabs.tsx` (insert four `TABS` entries)

**Interfaces:**
- Consumes: `FramesPanel`, `HeatmapPanel`, `MeasurementsPanel`, `MeasurementItem`, `TextPanel`, `findPanel`, `isAnomalous` (Task 8, `lib/panels.ts`); `TABS` / `TabDef` (Task 8).
- Produces: `lib/colormap.ts`: `magma(t: number): [number, number, number]`, `MAGMA_CSS: string` (CSS `linear-gradient`), used by the Heatmap and Frequency tabs.

- [ ] **Step 1: `frontend/lib/colormap.ts`**

```ts
// Same magma-like ramp the backend uses for Grad-CAM overlays (fsv_evidence._MAGMA).
const STOPS: [number, [number, number, number]][] = [
  [0, [0, 0, 4]],
  [0.25, [81, 18, 124]],
  [0.5, [183, 55, 121]],
  [0.75, [252, 137, 97]],
  [1, [252, 253, 191]],
];

export function magma(t: number): [number, number, number] {
  const x = Math.min(Math.max(t, 0), 1);
  for (let i = 1; i < STOPS.length; i++) {
    const [p1, c1] = STOPS[i];
    const [p0, c0] = STOPS[i - 1];
    if (x <= p1) {
      const f = (x - p0) / (p1 - p0);
      return [0, 1, 2].map((k) => Math.round(c0[k] + (c1[k] - c0[k]) * f)) as [number, number, number];
    }
  }
  return STOPS[STOPS.length - 1][1];
}

export const MAGMA_CSS = `linear-gradient(to right, ${STOPS.map(
  ([p, c]) => `rgb(${c[0]} ${c[1]} ${c[2]}) ${p * 100}%`,
).join(", ")})`;
```

- [ ] **Step 2: `frontend/components/result/HeatmapTab.tsx`**

```tsx
"use client";
/* eslint-disable @next/next/no-img-element -- base64 frames from the API, not optimisable */
import { useEffect, useState } from "react";
import type { FramesPanel } from "@/lib/panels";
import { MAGMA_CSS } from "@/lib/colormap";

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
  const maxIntensity = Math.max(...frames.map((x) => x.intensity), 1e-9);
  const step = (d: number) => { setPlaying(false); setI((x) => (x + d + frames.length) % frames.length); };

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_17rem]">
        <figure className="relative mx-auto aspect-square w-full max-w-md overflow-hidden rounded-xl bg-black">
          <img src={`data:image/jpeg;base64,${f.image}`} alt={`Face crop, frame ${i + 1} of ${frames.length}`}
               className="absolute inset-0 h-full w-full object-cover" />
          <img src={`data:image/png;base64,${f.overlay}`} alt="" aria-hidden="true"
               className="absolute inset-0 h-full w-full object-cover transition-opacity duration-150"
               style={{ opacity }} />
          <figcaption className="num chip absolute left-2 top-2 bg-black/60 text-white">
            frame {i + 1}/{frames.length}{f.t !== null ? ` · ${f.t.toFixed(2)} s` : ""}
          </figcaption>
        </figure>

        <div className="space-y-5">
          <div className="flex items-center gap-2">
            <button type="button" className="btn-ghost focus-ring px-3" onClick={() => step(-1)} aria-label="Previous frame">‹</button>
            <button type="button" className="btn-secondary focus-ring flex-1" onClick={() => setPlaying((p) => !p)}>
              {playing ? "Pause" : "Play"}
            </button>
            <button type="button" className="btn-ghost focus-ring px-3" onClick={() => step(1)} aria-label="Next frame">›</button>
          </div>
          <label className="block text-sm font-semibold">
            Overlay opacity <span className="num text-ink-muted">{Math.round(opacity * 100)}%</span>
            <input type="range" min={0} max={1} step={0.05} value={opacity}
                   onChange={(e) => setOpacity(Number(e.target.value))}
                   className="mt-2 w-full accent-brand-orange" />
          </label>
          <div className="text-sm">
            <div className="font-semibold">Heat on this frame</div>
            <div className="num text-2xl font-bold">{(f.intensity * 100).toFixed(1)}%</div>
            <div className="text-xs text-ink-muted">mean Grad-CAM value; frames share one scale</div>
          </div>
          <div>
            <div className="h-2.5 rounded-full" style={{ background: MAGMA_CSS }} aria-hidden="true" />
            <div className="mt-1 flex justify-between text-xs text-ink-muted"><span>low influence</span><span>high influence</span></div>
          </div>
        </div>
      </div>

      <div className="flex gap-2 overflow-x-auto pb-2" role="listbox" aria-label="Frames">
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
              <span className="block h-full bg-brand-orange" style={{ width: `${(fr.intensity / maxIntensity) * 100}%` }} />
            </span>
            <span className="sr-only">Frame {k + 1}</span>
          </button>
        ))}
      </div>
      {panel.caption && <p className="text-sm text-ink-muted">{panel.caption}</p>}
    </div>
  );
}
```

- [ ] **Step 3: `frontend/components/result/FrequencyTab.tsx`**

```tsx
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
```

- [ ] **Step 4: `frontend/components/result/MeasurementsTab.tsx`**

```tsx
"use client";
import { useState } from "react";
import { motion } from "motion/react";
import { isAnomalous, type MeasurementItem, type MeasurementsPanel } from "@/lib/panels";

function Bar({ it }: { it: MeasurementItem }) {
  if (it.p5 === null || it.p95 === null) {
    return <span className="text-xs text-ink-muted">no reference range</span>;
  }
  const lo = Math.min(it.p5, it.value);
  const hi = Math.max(it.p95, it.value);
  const pad = (hi - lo) * 0.15 || Math.abs(hi) * 0.1 || 1;
  const a = lo - pad;
  const b = hi + pad;
  const x = (v: number) => ((v - a) / (b - a)) * 100;
  const bad = isAnomalous(it);
  return (
    <div className="relative h-3 w-full rounded-full bg-surface-muted" aria-hidden="true">
      <div className="absolute inset-y-0 rounded-full bg-brand-teal/30"
           style={{ left: `${x(it.p5)}%`, width: `${x(it.p95) - x(it.p5)}%` }} />
      <motion.div
        className={`absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white ${
          bad ? "bg-verdict-fake shadow-[0_0_12px_rgba(226,31,37,0.8)]" : "bg-navy-900 dark:bg-white"}`}
        initial={{ left: "50%" }}
        animate={{ left: `${x(it.value)}%` }}
        transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
      />
    </div>
  );
}

export default function MeasurementsTab({ panel }: { panel: MeasurementsPanel }) {
  const [open, setOpen] = useState<string | null>(null);
  const items = [...panel.items].sort((p, q) => Number(isAnomalous(q)) - Number(isAnomalous(p)));
  const flagged = items.filter(isAnomalous).length;
  return (
    <div className="space-y-5">
      <p className="text-sm">
        <strong className={flagged ? "text-verdict-fake" : "text-verdict-real"}>{flagged} of {items.length}</strong>{" "}
        measurements fall outside the 5th–95th percentile range of real training videos (the shaded band).
      </p>
      <ul className="divide-y divide-line">
        {items.map((it) => {
          const bad = isAnomalous(it);
          const hasInfo = !!(it.meaning || it.why);
          return (
            <li key={it.name} className="py-3">
              <button
                type="button"
                onClick={() => hasInfo && setOpen(open === it.name ? null : it.name)}
                aria-expanded={hasInfo ? open === it.name : undefined}
                className={`focus-ring grid w-full grid-cols-1 items-center gap-2 rounded-lg text-left sm:grid-cols-[12rem_1fr_7rem] ${hasInfo ? "cursor-pointer" : "cursor-default"}`}
              >
                <span className="flex items-center gap-2 font-semibold">
                  <span className="num truncate text-sm">{it.name}</span>
                  {bad && <span className="chip bg-verdict-fake/10 text-verdict-fake">ANOMALOUS</span>}
                </span>
                <Bar it={it} />
                <span className="num text-right text-sm">
                  {it.value.toFixed(4)}
                  {it.percentile !== null && <span className="block text-xs text-ink-muted">{it.percentile.toFixed(0)}th pct</span>}
                </span>
              </button>
              {open === it.name && (
                <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }}
                            className="mt-2 rounded-lg bg-surface-muted p-3 text-sm">
                  {it.meaning && <p><strong>Measures:</strong> {it.meaning}.</p>}
                  {it.why && <p className="mt-1"><strong>Why it matters:</strong> {it.why}.</p>}
                </motion.div>
              )}
            </li>
          );
        })}
      </ul>
      {panel.caption && <p className="text-sm text-ink-muted">{panel.caption}</p>}
    </div>
  );
}
```

- [ ] **Step 5: `frontend/components/result/ExplanationTab.tsx`**

```tsx
import type { TextPanel } from "@/lib/panels";

export default function ExplanationTab({ panels }: { panels: TextPanel[] }) {
  return (
    <div className="space-y-8">
      {panels.map((p) => (
        <article key={p.title} className="space-y-3">
          <h3 className="text-lg font-extrabold">{p.title}</h3>
          {p.paragraphs.map((s, k) => (
            <p key={k} className={k === 0 ? "text-base font-semibold leading-relaxed" : "leading-relaxed text-ink-muted"}>{s}</p>
          ))}
          {p.caption && <p className="text-xs text-ink-muted">{p.caption}</p>}
        </article>
      ))}
    </div>
  );
}
```

- [ ] **Step 6: Register the tabs**

In `frontend/components/result/ResultTabs.tsx`, add imports:

```tsx
import { findPanel, getPanels, type TextPanel } from "@/lib/panels";
import HeatmapTab from "./HeatmapTab";
import FrequencyTab from "./FrequencyTab";
import MeasurementsTab from "./MeasurementsTab";
import ExplanationTab from "./ExplanationTab";
```

and replace the line `// Task 9 inserts: heatmap, frequency, measurements, explanation` with:

```tsx
  {
    id: "heatmap", label: "Heatmap",
    available: (r) => !!findPanel(r.details, "frames"),
    render: (r) => <HeatmapTab panel={findPanel(r.details, "frames")!} />,
  },
  {
    id: "frequency", label: "Frequency evidence",
    available: (r) => !!findPanel(r.details, "heatmap"),
    render: (r) => <FrequencyTab panel={findPanel(r.details, "heatmap")!} />,
  },
  {
    id: "measurements", label: "Measurements",
    available: (r) => (findPanel(r.details, "measurements")?.items.length ?? 0) > 0,
    render: (r) => <MeasurementsTab panel={findPanel(r.details, "measurements")!} />,
  },
  {
    id: "explanation", label: "Explanation",
    available: (r) => !!findPanel(r.details, "text"),
    render: (r) => <ExplanationTab panels={getPanels(r.details).filter((p): p is TextPanel => p.type === "text")} />,
  },
```

- [ ] **Step 7: Lint, build, verify by hand**

Run: `cd frontend && npm run lint && npm run build` → pass.
With a demo clip: six tabs appear in order Overview, Heatmap, Frequency evidence, Measurements, Explanation, Technical. Heatmap: opens on the hottest frame; opacity slider fades the overlay; Play cycles frames; filmstrip scrolls inside its box on a 360px-wide window (no page scroll). Frequency: hover shows ring/bin/value. Measurements: anomalies first, red glow; clicking a row with a meaning expands it. An image or audio result shows only Overview + Technical.

- [ ] **Step 8: Commit**

```bash
git add frontend
git commit -m "feat(frontend): heatmap scrubber, frequency map, measurement bars and explanation tabs" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

When done, reply with: the files you changed, the test/lint/build output (last lines), and the commit hash.
