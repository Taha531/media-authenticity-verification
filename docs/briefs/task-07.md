# Copilot brief 7 of 12: Home page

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

### Task 7: Home page

**Files:**
- Modify: `frontend/app/page.tsx` (replace)
- Modify: `frontend/lib/content.ts` (append `MEDIA_CARDS`, `HOW_STEPS`)

**Interfaces:**
- Consumes: `UploadZone` (`tone="dark"`), `setPendingFile`, `listModels(): Promise<ModelInfo[]>` (existing in `lib/api.ts`), `Reveal`, `BRAND`.
- Produces: `MEDIA_CARDS: {type: "video" | "image" | "audio"; title: string; blurb: string}[]`, `HOW_STEPS: {title: string; text: string}[]` in `lib/content.ts`.

- [ ] **Step 1: Append to `frontend/lib/content.ts`**

```ts
export const MEDIA_CARDS = [
  { type: "video" as const, title: "Video",
    blurb: "Face-swap detection over sampled face frames, with Grad-CAM heatmaps and temporal frequency evidence." },
  { type: "image" as const, title: "Image",
    blurb: "Frequency-domain forensics (DCT, radial FFT, texture) that pick up generation and editing traces." },
  { type: "audio" as const, title: "Audio",
    blurb: "Speech anti-spoofing that flags synthetic voices from modern text-to-speech generators." },
];

export const HOW_STEPS = [
  { title: "Upload", text: "Drop an image, video or audio file. Nothing is stored." },
  { title: "Route", text: "The file type decides which installed model runs." },
  { title: "Analyse", text: "The model scores the file and forensic measurements are taken." },
  { title: "Explain", text: "You get a verdict, a probability, and the evidence behind it." },
];
```

- [ ] **Step 2: Replace `frontend/app/page.tsx`**

```tsx
"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { motion } from "motion/react";
import UploadZone from "@/components/UploadZone";
import Reveal from "@/components/site/Reveal";
import { listModels, type ModelInfo } from "@/lib/api";
import { BRAND, HOW_STEPS, MEDIA_CARDS } from "@/lib/content";
import { setPendingFile } from "@/lib/pendingUpload";

const ICON: Record<string, React.ReactNode> = {
  video: <path d="M3 6h12v12H3zM15 10l6-3v10l-6-3" />,
  image: <path d="M3 5h18v14H3zM3 16l5-5 4 4 3-3 6 6M15 9h.01" />,
  audio: <path d="M4 10v4M8 7v10M12 4v16M16 8v8M20 11v2" />,
};

export default function Home() {
  const router = useRouter();
  const [models, setModels] = useState<ModelInfo[] | null>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    listModels().then(setModels).catch(() => setOffline(true));
  }, []);

  const defaultFor = (t: string) => models?.find((m) => m.media_type === t && m.is_default && m.enabled);

  return (
    <>
      <section className="relative overflow-hidden bg-navy-900 text-white">
        <div aria-hidden="true" className="pointer-events-none absolute inset-0 bg-cover bg-bottom opacity-25"
             style={{ backgroundImage: `url(${BRAND.mesh})` }} />
        <div aria-hidden="true"
             className="pointer-events-none absolute inset-x-0 top-0 h-24 animate-scan bg-gradient-to-b from-transparent via-brand-orange/15 to-transparent" />
        <div className="container-page relative grid items-center gap-10 py-16 md:py-24 lg:grid-cols-2">
          <div>
            <motion.p initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
              className="mb-3 text-xs font-extrabold uppercase tracking-[0.2em] text-brand-orange">
              PESU C-ISFCR · Deepfake forensics
            </motion.p>
            <motion.h1 initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}
              className="text-4xl font-extrabold leading-tight tracking-tight md:text-6xl">
              Is this media <span className="text-brand-orange">real</span>?
            </motion.h1>
            <motion.p initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}
              className="mt-4 max-w-xl text-lg text-slate-300">
              Upload an image, video or audio clip. Get a verdict, the probability behind it, and the
              forensic evidence that explains it.
            </motion.p>
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.35 }}
              className="mt-6 flex flex-wrap gap-3">
              <Link href="/how-it-works" className="btn-ghost focus-ring border-white/30 text-white hover:bg-white/10">How it works</Link>
              <Link href="/models" className="btn-ghost focus-ring border-white/30 text-white hover:bg-white/10">See the models</Link>
            </motion.div>
          </div>
          <motion.div initial={{ opacity: 0, scale: 0.96 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.2 }}>
            <UploadZone tone="dark" onPick={(f) => { setPendingFile(f); router.push("/analyze"); }} />
          </motion.div>
        </div>
      </section>

      <section className="container-page py-16">
        <Reveal>
          <h2 className="text-2xl font-extrabold md:text-3xl">Three media types, one place</h2>
          <p className="mt-2 text-ink-muted">Each upload is routed to the default model for its type.</p>
        </Reveal>
        {offline && (
          <p role="status" className="mt-4 rounded-lg bg-verdict-uncertain/10 px-4 py-3 text-sm text-verdict-uncertain">
            The analysis server is not reachable, so model status is unknown.
          </p>
        )}
        <div className="mt-8 grid gap-6 md:grid-cols-3">
          {MEDIA_CARDS.map((c, i) => {
            const m = defaultFor(c.type);
            return (
              <Reveal key={c.type} delay={i * 0.1} className="h-full">
                <motion.div whileHover={{ y: -6 }} className="card h-full p-6">
                  <div className="mb-4 grid h-12 w-12 place-items-center rounded-xl bg-navy-900 text-brand-orange">
                    <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">{ICON[c.type]}</svg>
                  </div>
                  <h3 className="text-lg font-extrabold">{c.title}</h3>
                  <p className="mt-2 text-sm text-ink-muted">{c.blurb}</p>
                  <div className="mt-4 text-sm">
                    {models === null && !offline ? (
                      <span className="text-ink-muted">Checking…</span>
                    ) : m ? (
                      <span className="chip bg-verdict-real/10 text-verdict-real">● {m.name}</span>
                    ) : (
                      <span className="chip bg-surface-muted text-ink-muted">No model installed</span>
                    )}
                  </div>
                </motion.div>
              </Reveal>
            );
          })}
        </div>
      </section>

      <section className="bg-surface py-16">
        <div className="container-page">
          <Reveal><h2 className="text-2xl font-extrabold md:text-3xl">How a file is checked</h2></Reveal>
          <div className="mt-8 grid gap-6 md:grid-cols-4">
            {HOW_STEPS.map((s, i) => (
              <Reveal key={s.title} delay={i * 0.1} className="h-full">
                <div className="relative h-full rounded-2xl border border-line p-5">
                  <span className="num text-3xl font-bold text-brand-orange" aria-label={`Step ${i + 1}`}>0{i + 1}</span>
                  <h3 className="mt-2 font-extrabold">{s.title}</h3>
                  <p className="mt-1 text-sm text-ink-muted">{s.text}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
```

- [ ] **Step 3: Lint, build, verify by hand**

Run: `cd frontend && npm run lint && npm run build` → pass.
Check: hero scan line drifts slowly; cards rise on hover and reveal on scroll; each card shows its installed model name (all three are installed); with the backend stopped the "not reachable" note appears; dropping a file in the hero lands on /analyze and starts.

- [ ] **Step 4: Commit**

```bash
git add frontend
git commit -m "feat(frontend): home page with hero upload, live model status and how-it-works strip" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

When done, reply with: the files you changed, the test/lint/build output (last lines), and the commit hash.
