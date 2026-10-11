# Copilot brief 10 of 12: Models page + How it works page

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

### Task 10: Models page + How it works page

**Files:**
- Modify: `frontend/lib/api.ts` (append research types + fetchers)
- Modify: `frontend/lib/content.ts` (append `MODEL_COPY`, `shortModelName`, `FIGURE_CAPTIONS`, `BRANCHES`, `GLOSSARY`)
- Create: `frontend/components/models/MetricChart.tsx`, `frontend/components/models/FigureGallery.tsx`, `frontend/components/how/ArchitectureDiagram.tsx`
- Modify: `frontend/app/models/page.tsx`, `frontend/app/how-it-works/page.tsx` (replace stubs)

**Interfaces:**
- Consumes: `GET /api/research`, `GET /api/research/figures/{name}` (Task 4); `listModels()`; `PageHeader`, `Reveal`.
- Produces: `lib/api.ts`: `type ResearchRow = Record<string, string | number | null>`, `type Research = { comparison; ablations; calibration; leakage; integrity: ResearchRow[]; figures: string[] }`, `getResearch(): Promise<Research>`, `figureUrl(name: string): string`.

- [ ] **Step 1: Append to `frontend/lib/api.ts`**

```ts
export type ResearchRow = Record<string, string | number | null>;
export type Research = {
  comparison: ResearchRow[];
  ablations: ResearchRow[];
  calibration: ResearchRow[];
  leakage: ResearchRow[];
  integrity: ResearchRow[];
  figures: string[];
};

export async function getResearch(): Promise<Research> {
  const r = await fetch(`${API_BASE}/api/research`);
  if (!r.ok) throw new Error(`Could not load research data (HTTP ${r.status})`);
  return r.json();
}

export const figureUrl = (name: string) =>
  `${API_BASE}/api/research/figures/${encodeURIComponent(name)}`;
```

- [ ] **Step 2: Append to `frontend/lib/content.ts`**

```ts
export const MODEL_COPY: Record<string, { detects: string; input: string; limits: string[] }> = {
  video: {
    detects: "Face-swap manipulation in talking-head video.",
    input: "16 evenly spaced frames; the face is detected and cropped, then scored by FSV-Net.",
    limits: [
      "Trained on Celeb-DF-v2 face swaps; other manipulation types are untested.",
      "Needs a visible face: if few frames contain one, the result is flagged unreliable.",
      "The landmark (LMF) branch is off for uploads, which carry no 81-point landmarks.",
    ],
  },
  image: {
    detects: "Generated or edited still images from frequency-domain traces.",
    input: "Image resized to 256 px and JPEG-normalised; 41 DCT, FFT and texture features feed an MLP.",
    limits: ["About 72% accurate (AUC 0.80) on its test set: an indicator, not proof."],
  },
  audio: {
    detects: "Synthetic speech from text-to-speech generators.",
    input: "Mono 16 kHz audio; the first ~4 seconds are scored by a fine-tuned AASIST model.",
    limits: [
      "Validated on 8 TTS generators (2023–2024) from one public dataset.",
      "Not validated on voice conversion, music, noisy or telephone audio.",
    ],
  },
};

/** Short label for a model row in Surya's result tables. */
export function shortModelName(full: string): string {
  if (full.includes("linear probe")) return "LMF probe";
  if (full.includes("PROPOSED")) return "C3";
  if (full.includes("TSC only")) return "C1";
  if (full.includes("LMF only")) return "C2";
  if (full.includes("conventional")) return "B0";
  return full;
}

export const FIGURE_CAPTIONS: Record<string, string> = {
  "comparison_dashboard.png": "All models side by side",
  "confidence_analysis.png": "How confident each model is",
  "confusion_matrices.png": "Confusion matrices at the 0.5 threshold",
  "dataset_composition.png": "What the training data contains",
  "dataset_samples.png": "Sample frames from the dataset",
  "efficiency.png": "Speed and size",
  "leakage_demonstration.png": "How identity leakage inflates scores",
  "lmf_pipeline.png": "The landmark (LMF) pipeline",
  "lmf_region_energy.png": "Where motion-compensated energy sits",
  "roc_pr_calibration.png": "ROC, precision-recall and calibration curves",
};

export const BRANCHES = [
  {
    id: "spatial", name: "Spatial", sub: "EfficientNet-B0 per frame", active: true,
    what: "An ImageNet-pretrained EfficientNet-B0 looks at each face frame for visual artefacts: blending edges, texture mismatches, odd lighting.",
    why: "The strongest general-purpose signal. Grad-CAM in the Heatmap tab shows which regions drove this branch.",
  },
  {
    id: "frequency", name: "Frequency", sub: "2-D FFT + azimuthal spectrum", active: true,
    what: "A CNN on each frame's log-magnitude Fourier spectrum plus an MLP on its ring-averaged power spectrum.",
    why: "Generators leave static spectral fingerprints: up-convolution checkerboards, diffusion noise floors, upsampling peaks.",
  },
  {
    id: "srm", name: "SRM", sub: "noise residuals", active: true,
    what: "Six fixed steganalysis (SRM) high-pass filters strip away image content and keep the noise residual, which a small CNN reads.",
    why: "A camera sensor and a generator leave different noise. Suppressing content makes that difference visible.",
  },
  {
    id: "tsc", name: "TSC", sub: "temporal spectral coherence", active: true,
    what: "Tracks how fine-detail spectral energy changes from frame to frame (the Frequency evidence tab shows this map).",
    why: "Real sensor noise flickers like white noise over time; computed detail from a generator is temporally smooth. This is the project's novel component.",
  },
  {
    id: "lmf", name: "LMF", sub: "landmark motion-compensated", active: false,
    what: "Warps every face onto a canonical template using 81 facial landmarks, removing head motion, then measures change inside the face versus along the blend seam.",
    why: "Head motion dominates raw pixel change; removing it geometrically isolates generator instability. Off for uploads: they carry no landmarks.",
  },
];

export const GLOSSARY = [
  { term: "Grad-CAM", text: "A heatmap of which image regions most increased the model's FAKE score, from the gradients of the last convolutional layer. It shows influence, not proof of manipulation." },
  { term: "P(manipulated)", text: "The model's probability that the input is manipulated. Not a real-world probability: it depends on what the model was trained on." },
  { term: "Uncertain band", text: "A range of probabilities around 0.5 where no side is claimed. Results there are shown as UNCERTAIN instead of forcing a verdict." },
  { term: "ROC-AUC", text: "How well a model ranks fake above real across every possible threshold. 0.5 is chance, 1.0 is perfect." },
  { term: "Balanced accuracy", text: "Accuracy averaged over the real and fake classes, so a model that calls everything FAKE scores 0.5 however many fakes there are." },
  { term: "Calibration (ECE, Brier)", text: "Whether a stated 80% really comes true about 80% of the time. Lower ECE and Brier are better." },
  { term: "Identity leakage", text: "When the same person appears in both training and test clips, scores look better than they are. Surya's split keeps identities apart, which is why his numbers are lower and more honest." },
  { term: "Percentile vs real videos", text: "Where this file's measurement sits among the real training videos. Below the 5th or above the 95th percentile is flagged as anomalous." },
];
```

- [ ] **Step 3: `frontend/components/models/MetricChart.tsx`**

```tsx
"use client";
import { useState } from "react";
import { motion } from "motion/react";

export type ChartRow = { name: string; short: string; values: Record<string, number | null> };

const METRICS = [
  { key: "ROC-AUC", label: "ROC-AUC", better: "higher", max: 1 },
  { key: "Balanced Acc.", label: "Balanced accuracy", better: "higher", max: 1 },
  { key: "ECE", label: "ECE (calibration error)", better: "lower", max: null },
  { key: "Brier", label: "Brier score", better: "lower", max: null },
] as const;

export default function MetricChart({ rows }: { rows: ChartRow[] }) {
  const [metric, setMetric] = useState<(typeof METRICS)[number]["key"]>("ROC-AUC");
  const m = METRICS.find((x) => x.key === metric)!;
  const vals = rows.map((r) => r.values[metric]).filter((v): v is number => typeof v === "number");
  const top = m.max ?? Math.max(...vals, 1e-9) * 1.15;
  return (
    <div className="space-y-5">
      <div role="radiogroup" aria-label="Metric" className="flex flex-wrap gap-2">
        {METRICS.map((x) => (
          <button key={x.key} type="button" role="radio" aria-checked={x.key === metric}
                  onClick={() => setMetric(x.key)}
                  className={`chip focus-ring border px-3 py-1.5 ${x.key === metric
                    ? "border-brand-orange bg-brand-orange text-white" : "border-line text-ink-muted hover:text-ink"}`}>
            {x.label}
          </button>
        ))}
      </div>
      <ul className="space-y-3">
        {rows.map((r) => {
          const v = r.values[metric];
          return (
            <li key={r.name} className="grid grid-cols-[4.5rem_1fr_4rem] items-center gap-3" title={r.name}>
              <span className="text-sm font-bold">{r.short}</span>
              <span className="h-6 overflow-hidden rounded-md bg-surface-muted">
                {typeof v === "number" && (
                  <motion.span
                    className={`block h-full rounded-md ${r.short === "C3" ? "bg-brand-orange" : r.short === "B0" ? "bg-navy-900 dark:bg-brand-teal" : "bg-brand-teal/70"}`}
                    initial={{ width: 0 }}
                    animate={{ width: `${(v / top) * 100}%` }}
                    transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
                  />
                )}
              </span>
              <span className="num text-right text-sm">{typeof v === "number" ? v.toFixed(3) : "n/a"}</span>
            </li>
          );
        })}
      </ul>
      <p className="text-xs text-ink-muted">{m.better === "higher" ? "Higher is better." : "Lower is better."} Hover a bar for the full model name.</p>
    </div>
  );
}
```

- [ ] **Step 4: `frontend/components/models/FigureGallery.tsx`**

```tsx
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
```

- [ ] **Step 5: Replace `frontend/app/models/page.tsx`**

```tsx
"use client";
import { useEffect, useState } from "react";
import PageHeader from "@/components/site/PageHeader";
import Reveal from "@/components/site/Reveal";
import MetricChart, { type ChartRow } from "@/components/models/MetricChart";
import FigureGallery from "@/components/models/FigureGallery";
import { getResearch, listModels, type ModelInfo, type Research, type ResearchRow } from "@/lib/api";
import { MODEL_COPY, shortModelName } from "@/lib/content";

const n = (v: ResearchRow[string]) => (typeof v === "number" ? v : null);

function chartRows(r: Research): ChartRow[] {
  const brier = new Map(r.calibration.map((c) => [String(c.model), n(c.Brier)]));
  return r.comparison.map((c) => {
    const name = String(c.Model);
    return {
      name,
      short: shortModelName(name),
      values: { "ROC-AUC": n(c["ROC-AUC"]), "Balanced Acc.": n(c["Balanced Acc."]),
                ECE: n(c.ECE), Brier: brier.get(name) ?? null },
    };
  });
}

function Table({ rows }: { rows: ResearchRow[] }) {
  if (!rows.length) return null;
  const cols = Object.keys(rows[0]);
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead><tr className="border-b border-line text-left text-ink-muted">
          {cols.map((c) => <th key={c} scope="col" className="py-2 pr-4 font-semibold">{c}</th>)}
        </tr></thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-b border-line">
              {cols.map((c) => (
                <td key={c} className={`py-2 pr-4 ${typeof r[c] === "number" ? "num" : ""}`}>
                  {typeof r[c] === "number" ? (r[c] as number).toFixed(4) : (r[c] ?? "—")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function ModelsPage() {
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [research, setResearch] = useState<Research | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    listModels().then(setModels).catch((e: Error) => setError(e.message));
    getResearch().then(setResearch).catch((e: Error) => setError(e.message));
  }, []);

  const rows = research ? chartRows(research) : [];
  const b0 = rows.find((r) => r.short === "B0")?.values["ROC-AUC"];
  const c3 = rows.find((r) => r.short === "C3")?.values["ROC-AUC"];

  return (
    <>
      <PageHeader eyebrow="Models" title="Detection models"
        subtitle="What each installed model detects, how it was evaluated, and where it falls short." />
      <div className="container-page space-y-16 py-12">
        {error && <p role="alert" className="text-verdict-fake">{error}</p>}

        <section>
          <h2 className="text-2xl font-extrabold">Installed models</h2>
          <div className="mt-6 grid gap-6 md:grid-cols-3">
            {models.map((m, i) => {
              const copy = MODEL_COPY[m.media_type];
              return (
                <Reveal key={m.id} delay={i * 0.08} className="h-full">
                  <article className="card h-full space-y-3 p-6">
                    <div className="flex items-center justify-between gap-2">
                      <span className="chip bg-navy-900 text-white">{m.media_type}</span>
                      {m.is_default && <span className="chip bg-verdict-real/10 text-verdict-real">default</span>}
                    </div>
                    <h3 className="font-extrabold">{m.name}</h3>
                    {copy && (<>
                      <p className="text-sm">{copy.detects}</p>
                      <p className="text-sm text-ink-muted">{copy.input}</p>
                      <ul className="list-disc space-y-1 pl-5 text-sm text-ink-muted">
                        {copy.limits.map((l) => <li key={l}>{l}</li>)}
                      </ul>
                    </>)}
                    <p className="num text-xs text-ink-muted">accepts {m.accepts.join(" ")}</p>
                  </article>
                </Reveal>
              );
            })}
          </div>
        </section>

        {rows.length > 0 && (
          <section className="grid gap-8 lg:grid-cols-2">
            <Reveal>
              <h2 className="text-2xl font-extrabold">FSV-Net variants compared</h2>
              <p className="mt-2 text-ink-muted">
                B0 is the conventional baseline (spatial + frequency + SRM). C1 adds TSC, C2 adds LMF, and C3 is the
                proposed full model with both. All were tested on an identity-disjoint split of Celeb-DF-v2.
              </p>
              {typeof b0 === "number" && typeof c3 === "number" && (
                <p className="mt-4 rounded-xl border-l-4 border-brand-orange bg-brand-orange/10 p-4 text-sm">
                  <strong>Reported as a negative result:</strong> the proposed C3 reaches ROC-AUC{" "}
                  <span className="num">{c3.toFixed(3)}</span>, below the B0 baseline&rsquo;s{" "}
                  <span className="num">{b0.toFixed(3)}</span>. The added channels did not help on honest,
                  identity-disjoint test data, and the project says so rather than hiding it.
                </p>
              )}
              <p className="mt-4 text-sm text-ink-muted">
                At the default 0.5 threshold every variant labels nearly every test clip FAKE (balanced accuracy
                ≈ 0.50), so the threshold-free ROC-AUC is the fairer comparison.
              </p>
            </Reveal>
            <Reveal delay={0.1}><div className="card p-6"><MetricChart rows={rows} /></div></Reveal>
          </section>
        )}

        {research && research.ablations.length > 0 && (
          <Reveal>
            <section>
              <h2 className="text-2xl font-extrabold">Ablations: does each channel help?</h2>
              <p className="mt-2 text-ink-muted">
                Change in ROC-AUC between two variants, with its confidence interval. &ldquo;RESOLVED&rdquo; means
                the interval excludes zero.
              </p>
              <div className="card mt-6 p-4"><Table rows={research.ablations} /></div>
            </section>
          </Reveal>
        )}

        {research && (research.leakage.length > 0 || research.integrity.length > 0) && (
          <Reveal>
            <section>
              <h2 className="text-2xl font-extrabold">Honest evaluation: identity leakage</h2>
              <p className="mt-2 text-ink-muted">
                If the same person appears in training and test clips, a detector can memorise faces instead of
                artefacts, and its score is inflated. Common splits leak identities heavily; this project&rsquo;s
                split shares none.
              </p>
              <div className="mt-6 grid gap-6 lg:grid-cols-2">
                {research.integrity.length > 0 && <div className="card p-4"><Table rows={research.integrity} /></div>}
                {research.leakage.length > 0 && <div className="card p-4"><Table rows={research.leakage} /></div>}
              </div>
            </section>
          </Reveal>
        )}

        {research && research.figures.length > 0 && (
          <section>
            <h2 className="text-2xl font-extrabold">Result figures</h2>
            <p className="mt-2 text-ink-muted">From Surya&rsquo;s evaluation. Click a figure to enlarge it.</p>
            <div className="mt-6"><FigureGallery figures={research.figures} /></div>
          </section>
        )}
      </div>
    </>
  );
}
```

- [ ] **Step 6: `frontend/components/how/ArchitectureDiagram.tsx`**

```tsx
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
```

- [ ] **Step 7: Replace `frontend/app/how-it-works/page.tsx`**

```tsx
import PageHeader from "@/components/site/PageHeader";
import Reveal from "@/components/site/Reveal";
import ArchitectureDiagram from "@/components/how/ArchitectureDiagram";
import { GLOSSARY, HOW_STEPS } from "@/lib/content";

export default function HowItWorksPage() {
  return (
    <>
      <PageHeader eyebrow="How it works" title="How the detection works"
        subtitle="From upload to verdict, and what each part of the video model looks for." />
      <div className="container-page space-y-16 py-12">
        <section>
          <h2 className="text-2xl font-extrabold">The pipeline</h2>
          <ol className="mt-6 grid gap-4 md:grid-cols-4">
            {HOW_STEPS.map((s, i) => (
              <li key={s.title} className="card p-5">
                <span className="num text-2xl font-bold text-brand-orange">0{i + 1}</span>
                <h3 className="mt-1 font-extrabold">{s.title}</h3>
                <p className="mt-1 text-sm text-ink-muted">{s.text}</p>
              </li>
            ))}
          </ol>
          <p className="mt-4 text-sm text-ink-muted">
            Each model runs in its own isolated process. The uploaded file is written to a temporary location,
            analysed, and deleted in the same request.
          </p>
        </section>

        <Reveal>
          <section>
            <h2 className="text-2xl font-extrabold">Inside FSV-Net (video)</h2>
            <p className="mt-2 text-ink-muted">Click a branch to see what it measures and why it is there.</p>
            <div className="mt-6"><ArchitectureDiagram /></div>
          </section>
        </Reveal>

        <Reveal>
          <section>
            <h2 className="text-2xl font-extrabold">Glossary</h2>
            <div className="mt-6 grid gap-3 md:grid-cols-2">
              {GLOSSARY.map((g) => (
                <details key={g.term} className="card group p-4">
                  <summary className="focus-ring cursor-pointer list-none font-bold">
                    <span className="mr-2 inline-block text-brand-orange transition group-open:rotate-90" aria-hidden="true">›</span>
                    {g.term}
                  </summary>
                  <p className="mt-2 text-sm text-ink-muted">{g.text}</p>
                </details>
              ))}
            </div>
          </section>
        </Reveal>
      </div>
    </>
  );
}
```

- [ ] **Step 8: Lint, build, verify by hand**

Run: `cd frontend && npm run lint && npm run build` → pass.
Check /models: three installed-model cards; chart animates when switching metric (C3 orange, B0 navy); the negative-result callout shows C3 0.631 vs B0 0.741; ablation and leakage tables render; figures load and open in a lightbox that closes on Escape, backdrop click and the Close button. Check /how-it-works: clicking branches swaps the side panel; LMF is dashed "off for uploads"; glossary items expand. Check 360px width: tables scroll inside their cards, not the page.

- [ ] **Step 9: Commit**

```bash
git add frontend
git commit -m "feat(frontend): models page with live research data and figures; interactive how-it-works" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

When done, reply with: the files you changed, the test/lint/build output (last lines), and the commit hash.
