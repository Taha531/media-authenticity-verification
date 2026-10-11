# Copilot brief 6 of 12: Analyze page — preview, step tracker, result header, error card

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

### Task 6: Analyze page — preview, step tracker, result header, error card

**Files:**
- Create: `frontend/lib/pendingUpload.ts`, `frontend/lib/result.ts`
- Create: `frontend/components/ui/Gauge.tsx`
- Create: `frontend/components/analyze/FilePreview.tsx`, `StepTracker.tsx`, `ResultHeader.tsx`, `ErrorCard.tsx`
- Modify: `frontend/components/UploadZone.tsx` (restyle + `disabled` + `tone`), `frontend/app/analyze/page.tsx` (replace stub), `frontend/app/page.tsx` (hand the file to /analyze)
- Delete: `frontend/components/ResultCard.tsx`

**Interfaces:**
- Consumes: `analyze(file)`, `isError`, `AnalyzeResult`, `AnalyzeSuccess` from `lib/api.ts` (existing); `downloadReportPdf(result, fileName)` from `lib/pdf.ts` (existing signature; Task 12 extends it).
- Produces:
  - `lib/pendingUpload.ts`: `setPendingFile(f: File): void`, `takePendingFile(): File | null` (returns once, then clears).
  - `lib/result.ts`: `gaugeValue(r: AnalyzeSuccess): { value: number; label: string }`, `thresholdMarks(r: AnalyzeSuccess): number[]`, `VERDICT_STYLE: Record<"FAKE" | "REAL" | "UNCERTAIN", { text: string; bg: string; ring: string; label: string }>`.
  - `<UploadZone onPick disabled? tone?: "light" | "dark" />`
  - `<Gauge value={0..1} label marks?={number[]} color />`
  - `<ResultHeader result fileName elapsedMs onReset />`, `<ErrorCard message title? onReset />`, `<FilePreview file />`, `<StepTracker mediaHint done />`.

- [ ] **Step 1: `frontend/lib/pendingUpload.ts`**

```ts
// Hands a File from the Home page to /analyze across a client-side navigation.
// A File cannot go in a URL; module state survives soft navigation.
let pending: File | null = null;

export function setPendingFile(f: File) {
  pending = f;
}

export function takePendingFile(): File | null {
  const f = pending;
  pending = null;
  return f;
}
```

- [ ] **Step 2: `frontend/lib/result.ts`**

```ts
import type { AnalyzeSuccess } from "@/lib/api";

type Decision = AnalyzeSuccess["decision"];

export const VERDICT_STYLE: Record<Decision, { text: string; bg: string; ring: string; label: string }> = {
  REAL: { text: "text-verdict-real", bg: "bg-verdict-real", ring: "#2b7a78", label: "Likely authentic" },
  FAKE: { text: "text-verdict-fake", bg: "bg-verdict-fake", ring: "#e21f25", label: "Likely manipulated" },
  UNCERTAIN: { text: "text-verdict-uncertain", bg: "bg-verdict-uncertain", ring: "#d97706", label: "Undecided" },
};

const num = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

/** P(manipulated) when the plugin reports it; otherwise the plugin's own score. */
export function gaugeValue(r: AnalyzeSuccess): { value: number; label: string } {
  const p = r.details?.p_fake;
  return num(p) ? { value: p, label: "P(manipulated)" } : { value: r.score, label: "Model score" };
}

/** Real/fake cut-offs to mark on the gauge, only when the plugin states them and p_fake is shown. */
export function thresholdMarks(r: AnalyzeSuccess): number[] {
  const d = r.details ?? {};
  if (!num(d.p_fake)) return [];
  const band = d.uncertain_band;
  if (Array.isArray(band) && band.length === 2 && band.every(num)) return band as number[];
  if (num(d.real_threshold) && num(d.fake_threshold)) return [d.real_threshold, d.fake_threshold];
  return [];
}
```

- [ ] **Step 3: `frontend/components/ui/Gauge.tsx`**

```tsx
"use client";
import { motion } from "motion/react";

const R = 70;
const C = 2 * Math.PI * R;

export default function Gauge({
  value, label, marks = [], color,
}: { value: number; label: string; marks?: number[]; color: string }) {
  const v = Math.min(Math.max(value, 0), 1);
  return (
    <div className="relative grid h-44 w-44 place-items-center">
      <svg viewBox="0 0 180 180" className="absolute inset-0 -rotate-90" aria-hidden="true">
        <circle cx="90" cy="90" r={R} fill="none" stroke="var(--line)" strokeWidth="14" />
        <motion.circle
          cx="90" cy="90" r={R} fill="none" stroke={color} strokeWidth="14" strokeLinecap="round"
          strokeDasharray={C}
          initial={{ strokeDashoffset: C }}
          animate={{ strokeDashoffset: C * (1 - v) }}
          transition={{ duration: 1.2, ease: [0.22, 1, 0.36, 1] }}
        />
        {marks.map((m) => {
          const a = 2 * Math.PI * m;
          return (
            <line
              key={m}
              x1={90 + (R - 11) * Math.cos(a)} y1={90 + (R - 11) * Math.sin(a)}
              x2={90 + (R + 11) * Math.cos(a)} y2={90 + (R + 11) * Math.sin(a)}
              stroke="var(--ink)" strokeWidth="2"
            />
          );
        })}
      </svg>
      <div className="text-center" role="img" aria-label={`${label} ${Math.round(v * 100)} percent`}>
        <div className="num text-4xl font-bold">{Math.round(v * 100)}%</div>
        <div className="text-xs font-semibold text-ink-muted">{label}</div>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Restyle `frontend/components/UploadZone.tsx`**

Replace the whole file with:

```tsx
"use client";
import { useRef, useState } from "react";

export default function UploadZone({
  onPick, disabled = false, tone = "light",
}: { onPick: (f: File) => void; disabled?: boolean; tone?: "light" | "dark" }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);

  function handle(f?: File | null) {
    if (!f || disabled) return;
    onPick(f);
  }

  const dark = tone === "dark";
  return (
    <>
      <button
        type="button"
        disabled={disabled}
        onDragOver={(e) => { e.preventDefault(); if (!disabled) setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); handle(e.dataTransfer.files?.[0]); }}
        onClick={() => inputRef.current?.click()}
        className={`focus-ring group relative w-full overflow-hidden rounded-2xl border-2 border-dashed px-6 py-12 text-center transition
          disabled:cursor-not-allowed disabled:opacity-60
          ${dark ? "border-white/30 bg-white/5 text-white hover:border-brand-orange hover:bg-white/10"
                 : "border-line bg-surface text-ink hover:border-brand-orange"}
          ${over ? "scale-[1.01] border-brand-orange" : ""}`}
      >
        <span className="relative mx-auto mb-4 grid h-14 w-14 place-items-center">
          <span className="absolute inset-0 animate-pulse-ring rounded-full bg-brand-orange/40" aria-hidden="true" />
          <span className="relative grid h-14 w-14 place-items-center rounded-full bg-brand-orange text-white">
            <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <path d="M12 16V4M7 9l5-5 5 5M4 20h16" />
            </svg>
          </span>
        </span>
        <p className="font-bold">{disabled ? "Analysis in progress…" : "Drop a file here, or click to choose"}</p>
        <p className={`mt-1 text-sm ${dark ? "text-slate-300" : "text-ink-muted"}`}>
          Image (JPG, PNG, WebP) · Video (MP4, MOV, WebM) · Audio (WAV, MP3, FLAC)
        </p>
      </button>
      <input
        ref={inputRef}
        type="file"
        hidden
        accept="image/*,video/*,audio/*"
        onChange={(e) => {
          const f = e.target.files?.[0];
          e.target.value = ""; // re-picking the same file fires again
          handle(f);
        }}
      />
    </>
  );
}
```

- [ ] **Step 5: `frontend/components/analyze/FilePreview.tsx`**

```tsx
"use client";
import { useEffect, useRef } from "react";

export default function FilePreview({ file }: { file: File }) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const imgRef = useRef<HTMLImageElement>(null);
  const audioRef = useRef<HTMLAudioElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const kind = file.type.split("/")[0];

  // Point the element at an object URL directly (no state: the lint rule
  // react-hooks/set-state-in-effect forbids a synchronous setState here).
  useEffect(() => {
    const el = videoRef.current ?? imgRef.current ?? audioRef.current;
    if (!el) return;
    const u = URL.createObjectURL(file);
    el.src = u;
    return () => URL.revokeObjectURL(u);
  }, [file, kind]);

  // Audio: draw the waveform (peak per pixel column) from the decoded samples.
  useEffect(() => {
    if (kind !== "audio") return;
    let cancelled = false;
    (async () => {
      try {
        const ctx = new AudioContext();
        const buf = await ctx.decodeAudioData(await file.arrayBuffer());
        void ctx.close();
        const canvas = canvasRef.current;
        if (cancelled || !canvas) return;
        const g = canvas.getContext("2d");
        if (!g) return;
        const data = buf.getChannelData(0);
        const { width: w, height: h } = canvas;
        const step = Math.max(1, Math.floor(data.length / w));
        g.clearRect(0, 0, w, h);
        g.fillStyle = "#2d80a6";
        for (let x = 0; x < w; x++) {
          let peak = 0;
          for (let i = x * step; i < Math.min((x + 1) * step, data.length); i++) {
            peak = Math.max(peak, Math.abs(data[i]));
          }
          const bar = Math.max(1, peak * h);
          g.fillRect(x, (h - bar) / 2, 1, bar);
        }
      } catch {
        /* undecodable in this browser: the <audio> player below still shows */
      }
    })();
    return () => { cancelled = true; };
  }, [file, kind]);

  return (
    <div className="card overflow-hidden">
      {kind === "video" && <video ref={videoRef} controls muted playsInline className="max-h-80 w-full bg-black object-contain" />}
      {kind === "image" && (
        // eslint-disable-next-line @next/next/no-img-element -- local object URL, not optimisable
        <img ref={imgRef} alt={`Preview of ${file.name}`} className="max-h-80 w-full bg-black/5 object-contain" />
      )}
      {kind === "audio" && (
        <div className="space-y-3 p-4">
          <canvas ref={canvasRef} width={800} height={120} className="h-24 w-full" aria-label="Audio waveform" />
          <audio ref={audioRef} controls className="w-full" />
        </div>
      )}
      <div className="flex items-center justify-between gap-3 border-t border-line px-4 py-2 text-sm">
        <span className="truncate font-semibold">{file.name}</span>
        <span className="num shrink-0 text-ink-muted">{(file.size / 1024 / 1024).toFixed(2)} MB</span>
      </div>
    </div>
  );
}
```

- [ ] **Step 6: `frontend/components/analyze/StepTracker.tsx`**

```tsx
"use client";
import { useEffect, useState } from "react";
import { motion } from "motion/react";

const STEPS = ["Uploading", "Detecting media type", "Running the model", "Building evidence"];

export default function StepTracker({ done }: { done: boolean }) {
  const [i, setI] = useState(0);
  useEffect(() => {
    if (done) return;
    // The backend sends no progress events: advance on a timer and hold on the last step.
    const t = setInterval(() => setI((x) => Math.min(x + 1, STEPS.length - 1)), 2500);
    return () => clearInterval(t);
  }, [done]);
  const current = done ? STEPS.length : i;

  return (
    <div className="card p-5">
      <ol className="space-y-3">
        {STEPS.map((s, k) => {
          const state = k < current ? "done" : k === current ? "active" : "todo";
          return (
            <li key={s} className="flex items-center gap-3">
              <span className={`grid h-7 w-7 place-items-center rounded-full text-xs font-bold
                ${state === "done" ? "bg-verdict-real text-white" : state === "active" ? "bg-brand-orange text-white" : "bg-surface-muted text-ink-muted"}`}>
                {state === "done" ? "✓" : k + 1}
              </span>
              <span className={state === "todo" ? "text-ink-muted" : "font-semibold"}>{s}</span>
              {state === "active" && (
                <motion.span
                  className="ml-auto h-1.5 w-16 overflow-hidden rounded-full bg-surface-muted"
                  aria-hidden="true"
                >
                  <motion.span
                    className="block h-full w-1/2 rounded-full bg-brand-orange"
                    animate={{ x: ["-100%", "200%"] }}
                    transition={{ duration: 1.2, repeat: Infinity, ease: "easeInOut" }}
                  />
                </motion.span>
              )}
            </li>
          );
        })}
      </ol>
      <p className="mt-4 text-xs text-ink-muted">
        Estimated progress. Video analysis on CPU usually takes 10–30 seconds.
      </p>
    </div>
  );
}
```

- [ ] **Step 7: `frontend/components/analyze/ErrorCard.tsx`**

```tsx
export default function ErrorCard({
  title = "No verdict", message, onReset,
}: { title?: string; message: string; onReset: () => void }) {
  return (
    <div role="alert" className="card border-l-4 border-l-verdict-uncertain p-6">
      <h2 className="text-xl font-extrabold">{title}</h2>
      <p className="mt-2 text-ink-muted">{message}</p>
      <p className="mt-2 text-sm text-ink-muted">No verdict is shown rather than a guess.</p>
      <button type="button" onClick={onReset} className="btn-ghost focus-ring mt-4">Try another file</button>
    </div>
  );
}
```

- [ ] **Step 8: `frontend/components/analyze/ResultHeader.tsx`**

```tsx
"use client";
import { motion } from "motion/react";
import type { AnalyzeSuccess } from "@/lib/api";
import { downloadReportPdf } from "@/lib/pdf";
import { gaugeValue, thresholdMarks, VERDICT_STYLE } from "@/lib/result";
import Gauge from "@/components/ui/Gauge";

export default function ResultHeader({
  result, fileName, elapsedMs, onReset,
}: { result: AnalyzeSuccess; fileName: string; elapsedMs: number; onReset: () => void }) {
  const style = VERDICT_STYLE[result.decision];
  const g = gaugeValue(result);
  const frames = result.details?.frames;
  return (
    <motion.section
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      className="card grid gap-6 p-6 md:grid-cols-[auto_1fr] md:items-center"
    >
      <div className="mx-auto">
        <Gauge value={g.value} label={g.label} marks={thresholdMarks(result)} color={style.ring} />
      </div>
      <div className="space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <motion.span
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ delay: 0.3, type: "spring", stiffness: 300 }}
            className={`chip ${style.bg} px-4 py-1.5 text-base text-white`}
          >
            {result.decision}
          </motion.span>
          <span className={`font-bold ${style.text}`}>{style.label}</span>
        </div>
        <p className="leading-relaxed">{result.explanation}</p>
        <dl className="flex flex-wrap gap-x-6 gap-y-1 text-sm text-ink-muted">
          <div><dt className="inline">Model: </dt><dd className="inline font-semibold text-ink">{result.model}</dd></div>
          <div><dt className="inline">Media: </dt><dd className="inline font-semibold text-ink">{result.media_type}</dd></div>
          {typeof frames === "number" && (
            <div><dt className="inline">Frames analysed: </dt><dd className="num inline text-ink">{frames}</dd></div>
          )}
          <div><dt className="inline">Time taken: </dt><dd className="num inline text-ink">{(elapsedMs / 1000).toFixed(1)} s</dd></div>
        </dl>
        <div className="flex flex-wrap gap-3 pt-1">
          <button type="button" className="btn-primary focus-ring" onClick={() => void downloadReportPdf(result, fileName)}>
            Download PDF report
          </button>
          <button type="button" className="btn-ghost focus-ring" onClick={onReset}>Analyze another</button>
        </div>
      </div>
    </motion.section>
  );
}
```

- [ ] **Step 9: Replace `frontend/app/analyze/page.tsx`**

```tsx
"use client";
import { useEffect, useRef, useState } from "react";
import PageHeader from "@/components/site/PageHeader";
import UploadZone from "@/components/UploadZone";
import FilePreview from "@/components/analyze/FilePreview";
import StepTracker from "@/components/analyze/StepTracker";
import ResultHeader from "@/components/analyze/ResultHeader";
import ErrorCard from "@/components/analyze/ErrorCard";
import { analyze, isError, type AnalyzeResult } from "@/lib/api";
import { takePendingFile } from "@/lib/pendingUpload";

const ERROR_TITLE: Record<string, string> = {
  unsupported_type: "Unsupported file type",
  no_model: "No model installed for this media type",
  model_failed: "The model could not analyse this file",
  network: "Analysis server unreachable",
};

export default function AnalyzePage() {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<AnalyzeResult | null>(null);
  const [elapsed, setElapsed] = useState(0);
  const started = useRef(false);

  async function run(f: File) {
    if (busy) return;                 // one analysis at a time
    setFile(f);
    setResult(null);
    setBusy(true);
    const t0 = performance.now();
    try {
      setResult(await analyze(f));
    } catch {
      setResult({ error: "network", message: "Could not reach the analysis server. Is the backend running on port 8000?" });
    } finally {
      setElapsed(performance.now() - t0);
      setBusy(false);
    }
  }

  useEffect(() => {
    if (started.current) return;      // StrictMode runs effects twice in dev
    started.current = true;
    const f = takePendingFile();
    // started from a microtask: a synchronous setState inside an effect fails
    // the react-hooks/set-state-in-effect lint rule
    if (f) queueMicrotask(() => void run(f));
    // eslint-disable-next-line react-hooks/exhaustive-deps -- run once on mount
  }, []);

  function reset() {
    setFile(null);
    setResult(null);
  }

  return (
    <>
      <PageHeader
        eyebrow="Analyze"
        title="Analyze media"
        subtitle="Upload an image, video or audio file. It is routed to the matching model, analysed locally, and deleted straight after."
      />
      <div className="container-page space-y-6 py-10">
        {!result && (
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="space-y-6">
              <UploadZone onPick={run} disabled={busy} />
              {busy && <StepTracker done={false} />}
            </div>
            {file && <FilePreview file={file} />}
          </div>
        )}
        {result && (isError(result) ? (
          <ErrorCard title={ERROR_TITLE[result.error] ?? "No verdict"} message={result.message} onReset={reset} />
        ) : (
          <>
            <ResultHeader result={result} fileName={file?.name ?? "file"} elapsedMs={elapsed} onReset={reset} />
            {/* Task 8 adds <ResultTabs result={result} /> here */}
          </>
        ))}
      </div>
    </>
  );
}
```

- [ ] **Step 10: Point the current Home page at /analyze; delete ResultCard**

Replace `frontend/app/page.tsx` with (Task 7 replaces it with the full Home):

```tsx
"use client";
import { useRouter } from "next/navigation";
import UploadZone from "@/components/UploadZone";
import { setPendingFile } from "@/lib/pendingUpload";

export default function Home() {
  const router = useRouter();
  return (
    <div className="container-page py-10">
      <UploadZone onPick={(f) => { setPendingFile(f); router.push("/analyze"); }} />
    </div>
  );
}
```

Delete `frontend/components/ResultCard.tsx`.

- [ ] **Step 11: Lint, build, verify by hand**

Run: `cd frontend && npm run lint && npm run build` → pass.
With backend + `npm run dev`:
- Drop a demo clip (`Deepfake-Detection/demo_clips/real/*.mp4`) on Home → lands on /analyze, preview plays, steps advance, then verdict + animated gauge with two threshold ticks.
- While it runs, try dropping a second file: the zone is disabled (Review Focus 5).
- Upload `Deepfake-Detection/seedance_segments/seg00_frame0.jpg` (image) and a `.wav` file (audio: waveform draws).
- Upload a `.txt` file → "Unsupported file type" card.
- Stop the backend, upload → "Analysis server unreachable".
- Review Focus 4 (result without `p_fake`): Claude checks this during review by rendering a hand-made result `{decision: "REAL", score: 0.7, details: {}}`; expected gauge 70% labelled "Model score" with no tick marks. Nothing to do here beyond the code above.

- [ ] **Step 12: Commit**

```bash
git add frontend
git commit -m "feat(frontend): analyze page with preview, step tracker, animated verdict gauge and error card" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

When done, reply with: the files you changed, the test/lint/build output (last lines), and the commit hash.
