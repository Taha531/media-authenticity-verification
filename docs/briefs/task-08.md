# Copilot brief 8 of 12: Result tabs, part 1 — tab shell, Overview, Technical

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

### Task 8: Result tabs, part 1 — tab shell, Overview, Technical

**Files:**
- Create: `frontend/lib/panels.ts`, `frontend/components/ui/CountUp.tsx`
- Create: `frontend/components/result/ResultTabs.tsx`, `OverviewTab.tsx`, `TechnicalTab.tsx`
- Modify: `frontend/app/analyze/page.tsx` (render `<ResultTabs>`)

**Interfaces:**
- Consumes: `AnalyzeSuccess` (`lib/api.ts`); panel shapes from Task 1.
- Produces:
  - `lib/panels.ts`: types `FramesPanel`, `HeatmapPanel`, `MeasurementsPanel`, `TextPanel`, `Panel`; `getPanels(details): Panel[]`; `findPanel<T extends Panel["type"]>(details, type: T): Extract<Panel, {type: T}> | undefined`; `isAnomalous(item): boolean`.
  - `components/result/ResultTabs.tsx` exports `TABS: TabDef[]` where `TabDef = { id: string; label: string; available: (r: AnalyzeSuccess) => boolean; render: (r: AnalyzeSuccess) => React.ReactNode }`. Task 9 inserts four entries.
  - `<CountUp value decimals? suffix? />`.

- [ ] **Step 1: `frontend/lib/panels.ts`**

```ts
export type FramesPanel = {
  type: "frames"; title: string; caption?: string;
  frames: { t: number | null; image: string; overlay: string; intensity: number }[];
};
export type HeatmapPanel = {
  type: "heatmap"; title: string; caption?: string;
  z: number[][]; x_label: string; y_label: string;
};
export type MeasurementItem = {
  name: string; value: number; p5: number | null; p95: number | null;
  percentile: number | null; meaning?: string; why?: string;
};
export type MeasurementsPanel = { type: "measurements"; title: string; caption?: string; items: MeasurementItem[] };
export type TextPanel = { type: "text"; title: string; caption?: string; paragraphs: string[] };
export type Panel = FramesPanel | HeatmapPanel | MeasurementsPanel | TextPanel;

const KNOWN = new Set(["frames", "heatmap", "measurements", "text"]);

/** Panels the backend validated; unknown types are ignored, never rendered. */
export function getPanels(details: Record<string, unknown> | undefined): Panel[] {
  const p = details?.panels;
  if (!Array.isArray(p)) return [];
  return p.filter((x): x is Panel => !!x && typeof x === "object" && KNOWN.has((x as Panel).type));
}

export function findPanel<T extends Panel["type"]>(
  details: Record<string, unknown> | undefined, type: T,
): Extract<Panel, { type: T }> | undefined {
  return getPanels(details).find((p) => p.type === type) as Extract<Panel, { type: T }> | undefined;
}

export function isAnomalous(i: MeasurementItem): boolean {
  return i.p5 !== null && i.p95 !== null && (i.value < i.p5 || i.value > i.p95);
}
```

- [ ] **Step 2: `frontend/components/ui/CountUp.tsx`**

```tsx
"use client";
import { useEffect, useRef } from "react";
import { animate, useInView, useReducedMotion } from "motion/react";

export default function CountUp({
  value, decimals = 0, suffix = "",
}: { value: number; decimals?: number; suffix?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });
  const reduce = useReducedMotion();
  useEffect(() => {
    const el = ref.current;
    if (!el || !inView) return;
    if (reduce) { el.textContent = value.toFixed(decimals) + suffix; return; }
    const c = animate(0, value, {
      duration: 1,
      ease: [0.22, 1, 0.36, 1],
      onUpdate: (v) => { el.textContent = v.toFixed(decimals) + suffix; },
    });
    return () => c.stop();
  }, [inView, value, decimals, suffix, reduce]);
  return <span ref={ref} className="num">{value.toFixed(decimals) + suffix}</span>;
}
```

- [ ] **Step 3: `frontend/components/result/OverviewTab.tsx`**

```tsx
import type { AnalyzeSuccess } from "@/lib/api";
import CountUp from "@/components/ui/CountUp";

type Stat = { label: string; value: number; decimals: number; suffix?: string };

function stats(d: Record<string, unknown>): Stat[] {
  const out: Stat[] = [];
  const n = (k: string) => (typeof d[k] === "number" && Number.isFinite(d[k]) ? (d[k] as number) : null);
  if (n("p_fake") !== null) out.push({ label: "P(manipulated)", value: n("p_fake")! * 100, decimals: 1, suffix: "%" });
  if (n("frames") !== null) out.push({ label: "Frames analysed", value: n("frames")!, decimals: 0 });
  if (n("face_ratio") !== null) out.push({ label: "Frames with a face", value: n("face_ratio")! * 100, decimals: 0, suffix: "%" });
  if (n("seconds_analysed") !== null) out.push({ label: "Seconds analysed", value: n("seconds_analysed")!, decimals: 1, suffix: " s" });
  if (n("clip_seconds") !== null) out.push({ label: "Clip length", value: n("clip_seconds")!, decimals: 1, suffix: " s" });
  return out;
}

export default function OverviewTab({ result }: { result: AnalyzeSuccess }) {
  const d = result.details ?? {};
  const s = stats(d);
  const faceRatio = typeof d.face_ratio === "number" ? d.face_ratio : null;
  const errors = Array.isArray(d.evidence_errors) ? (d.evidence_errors as string[]) : [];
  const limitations = typeof d.limitations === "string" ? d.limitations : null;
  return (
    <div className="space-y-6">
      {faceRatio !== null && faceRatio < 0.6 && (
        <p role="alert" className="rounded-xl border border-verdict-uncertain/40 bg-verdict-uncertain/10 px-4 py-3 text-sm">
          <strong>Low reliability:</strong> a face was found in only {Math.round(faceRatio * 100)}% of the sampled
          frames, so the model mostly saw centre crops. Treat this verdict as unreliable.
        </p>
      )}
      {s.length > 0 && (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          {s.map((x) => (
            <div key={x.label} className="rounded-xl border border-line p-4">
              <div className="text-2xl font-bold"><CountUp value={x.value} decimals={x.decimals} suffix={x.suffix} /></div>
              <div className="mt-1 text-xs font-semibold text-ink-muted">{x.label}</div>
            </div>
          ))}
        </div>
      )}
      <div>
        <h3 className="mb-2 font-extrabold">Summary</h3>
        <p className="leading-relaxed text-ink-muted">{result.explanation}</p>
      </div>
      {limitations && (
        <div>
          <h3 className="mb-2 font-extrabold">Limitations</h3>
          <p className="text-sm leading-relaxed text-ink-muted">{limitations}</p>
        </div>
      )}
      {errors.length > 0 && (
        <div>
          <h3 className="mb-2 font-extrabold">Evidence not available for this file</h3>
          <ul className="list-disc space-y-1 pl-5 text-sm text-ink-muted">
            {errors.map((e) => <li key={e}>{e}</li>)}
          </ul>
        </div>
      )}
      <p className="text-xs text-ink-muted">
        The percentage is the model&rsquo;s probability of manipulation for this input, not a certainty that the
        media is fake. A low score means no evidence of the artefacts this model measures; it is not a certificate
        of authenticity.
      </p>
    </div>
  );
}
```

- [ ] **Step 4: `frontend/components/result/TechnicalTab.tsx`**

```tsx
import type { AnalyzeSuccess } from "@/lib/api";

function show(v: unknown): string {
  if (typeof v === "number") return Number.isInteger(v) ? String(v) : v.toFixed(4);
  if (typeof v === "string") return v;
  return JSON.stringify(v);
}

export default function TechnicalTab({ result }: { result: AnalyzeSuccess }) {
  const { panels, ...rest } = result.details ?? {};
  const rows = Object.entries({ decision: result.decision, score: result.score, model: result.model,
                                media_type: result.media_type, ...rest });
  const raw = { ...result, details: { ...rest, panels: Array.isArray(panels) ? `${panels.length} panel(s) omitted` : undefined } };
  return (
    <div className="space-y-6">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <tbody>
            {rows.map(([k, v]) => (
              <tr key={k} className="border-b border-line">
                <th scope="row" className="py-2 pr-4 text-left font-semibold text-ink-muted">{k}</th>
                <td className="num py-2 break-all">{show(v)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <details className="rounded-xl border border-line p-4">
        <summary className="cursor-pointer font-semibold">Raw JSON response</summary>
        <pre className="num mt-3 max-h-96 overflow-auto text-xs">{JSON.stringify(raw, null, 2)}</pre>
      </details>
    </div>
  );
}
```

- [ ] **Step 5: `frontend/components/result/ResultTabs.tsx`**

```tsx
"use client";
import { useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { AnalyzeSuccess } from "@/lib/api";
import OverviewTab from "./OverviewTab";
import TechnicalTab from "./TechnicalTab";

export type TabDef = {
  id: string;
  label: string;
  available: (r: AnalyzeSuccess) => boolean;
  render: (r: AnalyzeSuccess) => React.ReactNode;
};

// Order = display order. A tab shows only when its data exists.
export const TABS: TabDef[] = [
  { id: "overview", label: "Overview", available: () => true, render: (r) => <OverviewTab result={r} /> },
  // Task 9 inserts: heatmap, frequency, measurements, explanation
  { id: "technical", label: "Technical", available: () => true, render: (r) => <TechnicalTab result={r} /> },
];

export default function ResultTabs({ result }: { result: AnalyzeSuccess }) {
  const tabs = TABS.filter((t) => t.available(result));
  const [active, setActive] = useState(tabs[0].id);
  const current = tabs.find((t) => t.id === active) ?? tabs[0];
  return (
    <section className="card overflow-hidden">
      <div role="tablist" aria-label="Result details" className="flex gap-1 overflow-x-auto border-b border-line px-2 pt-2">
        {tabs.map((t) => (
          <button
            key={t.id}
            role="tab"
            id={`tab-${t.id}`}
            aria-selected={t.id === current.id}
            aria-controls={`panel-${t.id}`}
            onClick={() => setActive(t.id)}
            className={`focus-ring relative shrink-0 rounded-t-lg px-4 py-3 text-sm font-bold transition-colors ${
              t.id === current.id ? "text-ink" : "text-ink-muted hover:text-ink"
            }`}
          >
            {t.label}
            {t.id === current.id && (
              <motion.span layoutId="result-tab" className="absolute inset-x-2 bottom-0 h-0.5 rounded-full bg-brand-orange" />
            )}
          </button>
        ))}
      </div>
      <AnimatePresence mode="wait">
        <motion.div
          key={current.id}
          id={`panel-${current.id}`}
          role="tabpanel"
          aria-labelledby={`tab-${current.id}`}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={{ duration: 0.2 }}
          className="p-6"
        >
          {current.render(result)}
        </motion.div>
      </AnimatePresence>
    </section>
  );
}
```

- [ ] **Step 6: Render the tabs on /analyze**

In `frontend/app/analyze/page.tsx`, add the import `import ResultTabs from "@/components/result/ResultTabs";` and replace the comment line `{/* Task 8 adds <ResultTabs result={result} /> here */}` with:

```tsx
            <ResultTabs result={result} />
```

- [ ] **Step 7: Lint, build, verify by hand**

Run: `cd frontend && npm run lint && npm run build` → pass.
Check with a video: Overview shows count-up stats (P(manipulated), frames, frames-with-face); Technical lists details without the huge panels blob and the raw JSON opens. With the audio file: Overview shows "Seconds analysed", "Clip length" and the plugin's limitations text. Tab underline slides; tab content fades.

- [ ] **Step 8: Commit**

```bash
git add frontend
git commit -m "feat(frontend): result tab shell with overview and technical tabs" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

When done, reply with: the files you changed, the test/lint/build output (last lines), and the commit hash.
