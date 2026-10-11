# Copilot brief 11 of 12: About page + Admin restyle + Report settings (watermark) card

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

### Task 11: About page + Admin restyle + Report settings (watermark) card

**Files:**
- Modify: `frontend/lib/api.ts` (append settings fetchers), `frontend/lib/content.ts` (append `CAN_CANNOT`)
- Create: `frontend/components/admin/WatermarkCard.tsx`
- Modify: `frontend/app/about/page.tsx` (replace stub), `frontend/app/admin/page.tsx` (restyle + card), `frontend/components/ModelTable.tsx` (restyle classes only)

**Interfaces:**
- Consumes: `GET`/`PUT /api/settings` (Task 4); `adminFail` (existing, in `lib/api.ts`).
- Produces: `lib/api.ts`: `DEFAULT_WATERMARK: string`, `getSettings(): Promise<{ watermark_text: string }>`, `putSettings(text: string, pw: string): Promise<{ watermark_text: string }>`. Task 12 uses `getSettings` and `DEFAULT_WATERMARK`.

- [ ] **Step 1: Append to `frontend/lib/api.ts`**

```ts
// Must match backend/app/app_settings.py DEFAULT_WATERMARK.
export const DEFAULT_WATERMARK = "PESU C-ISFCR · Media Authenticity Verification";

export async function getSettings(): Promise<{ watermark_text: string }> {
  const r = await fetch(`${API_BASE}/api/settings`);
  if (!r.ok) throw new Error(`Could not load settings (HTTP ${r.status})`);
  return r.json();
}

export async function putSettings(text: string, pw: string): Promise<{ watermark_text: string }> {
  const r = await fetch(`${API_BASE}/api/settings`, {
    method: "PUT",
    headers: { "Content-Type": "application/json", "X-Admin-Password": pw },
    body: JSON.stringify({ watermark_text: text }),
  });
  if (r.status === 422) {
    // FastAPI validation error: surface the first message
    const body = await r.json().catch(() => null);
    const msg = body?.detail?.[0]?.msg ?? "Invalid watermark text.";
    throw new Error(String(msg).replace(/^Value error, /, ""));
  }
  if (!r.ok) return adminFail(r, "save failed");
  return r.json();
}
```

- [ ] **Step 2: `frontend/components/admin/WatermarkCard.tsx`**

```tsx
"use client";
import { useEffect, useState } from "react";
import { getSettings, putSettings } from "@/lib/api";

const MAX = 80;

export default function WatermarkCard({ pw }: { pw: string }) {
  const [text, setText] = useState("");
  const [saved, setSaved] = useState<string | null>(null);
  const [status, setStatus] = useState<{ ok: boolean; msg: string } | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getSettings()
      .then((s) => { setText(s.watermark_text); setSaved(s.watermark_text); })
      .catch((e: Error) => setStatus({ ok: false, msg: e.message }));
  }, []);

  async function save() {
    setBusy(true);
    try {
      const s = await putSettings(text, pw);
      setText(s.watermark_text);
      setSaved(s.watermark_text);
      setStatus({ ok: true, msg: s.watermark_text ? "Watermark saved." : "Watermark turned off." });
    } catch (e) {
      setStatus({ ok: false, msg: (e as Error).message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card space-y-4 p-6">
      <div>
        <h3 className="text-lg font-extrabold">Report settings</h3>
        <p className="text-sm text-ink-muted">
          Text printed diagonally on every page of downloaded PDF reports. Leave empty to turn it off.
        </p>
      </div>
      <div className="grid gap-6 md:grid-cols-[1fr_12rem]">
        <div className="space-y-2">
          <label htmlFor="wm" className="text-sm font-semibold">Watermark text</label>
          <input
            id="wm"
            value={text}
            maxLength={MAX}
            onChange={(e) => { setText(e.target.value); setStatus(null); }}
            className="focus-ring w-full rounded-lg border border-line bg-surface px-3 py-2"
          />
          <div className="flex items-center justify-between text-xs text-ink-muted">
            <span>Latin characters only (PDF font limit).</span>
            <span className="num">{text.length}/{MAX}</span>
          </div>
          <div className="flex items-center gap-3 pt-1">
            <button type="button" onClick={save} disabled={busy || saved === null || text === saved}
                    className="btn-primary focus-ring">
              {busy ? "Saving…" : "Save"}
            </button>
            {status && (
              <span role="status" className={`text-sm ${status.ok ? "text-verdict-real" : "text-verdict-fake"}`}>
                {status.msg}
              </span>
            )}
          </div>
        </div>
        {/* live preview of a report page */}
        <div aria-hidden="true" className="relative aspect-[1/1.414] overflow-hidden rounded-md border border-line bg-white shadow-sm">
          <div className="space-y-1.5 p-3">
            <div className="h-2 w-2/3 rounded bg-slate-300" />
            <div className="h-1.5 w-full rounded bg-slate-200" />
            <div className="h-1.5 w-5/6 rounded bg-slate-200" />
            <div className="h-1.5 w-4/6 rounded bg-slate-200" />
          </div>
          {text.trim() && (
            <span className="absolute left-1/2 top-1/2 w-[140%] -translate-x-1/2 -translate-y-1/2 -rotate-[35deg] text-center text-[0.7rem] font-bold text-slate-400/60">
              {text.trim()}
            </span>
          )}
        </div>
      </div>
    </section>
  );
}
```

- [ ] **Step 3: Restyle `frontend/app/admin/page.tsx`**

Keep every handler and all logic exactly as it is. Change only the JSX wrappers and classes, and add the card:
- Add imports: `import PageHeader from "@/components/site/PageHeader";` and `import WatermarkCard from "@/components/admin/WatermarkCard";`.
- Login view: return

```tsx
      <>
        <PageHeader eyebrow="Admin" title="Administration" />
        <div className="container-page py-12">
          <form
            className="card mx-auto max-w-sm space-y-3 p-6"
            onSubmit={(e) => { e.preventDefault(); setAuthed(true); }}
          >
            <label htmlFor="pw" className="text-sm font-semibold">Admin password</label>
            <input id="pw" type="password" value={pw} onChange={(e) => setPw(e.target.value)}
                   className="focus-ring w-full rounded-lg border border-line bg-surface px-3 py-2" />
            <button type="submit" className="btn-secondary focus-ring w-full">Enter</button>
          </form>
        </div>
      </>
```

- Authed view: wrap in `<><PageHeader eyebrow="Admin" title="Model administration" /> <div className="container-page space-y-8 py-12"> … </div></>`; put `{msg && <p role="alert" className="text-verdict-fake">{msg}</p>}` first, then `<section className="card p-4">` around `<ModelTable …/>`, then the existing "Add a model" box with its outer class changed to `card space-y-3 p-6` and its two inputs' classes to `focus-ring w-full rounded-lg border border-line bg-surface px-3 py-2`, then `<WatermarkCard pw={pw} />` last.

- [ ] **Step 4: Restyle `frontend/components/ModelTable.tsx`**

Classes only, no logic changes: wrap the `<table>` in `<div className="overflow-x-auto">`; header row `text-left text-ink-muted`; each body row `border-b border-line`; action buttons use `btn-ghost focus-ring px-2.5 py-1 text-xs`, and the delete button additionally `text-verdict-fake`; the empty state uses `text-ink-muted`.

- [ ] **Step 5: Append to `frontend/lib/content.ts`**

```ts
export const CAN_CANNOT = {
  can: [
    "Flag media that shows the artefacts its models were trained to detect.",
    "Show the probability behind each verdict and the evidence it rests on.",
    "Say UNCERTAIN instead of guessing when the evidence is weak.",
  ],
  cannot: [
    "Prove that media is authentic: a low score means no known artefacts were found, nothing more.",
    "Reliably judge manipulation types or generators its models never saw in training.",
    "Replace a forensic expert for legal or high-stakes decisions.",
  ],
};
```

- [ ] **Step 6: Replace `frontend/app/about/page.tsx`**

```tsx
import PageHeader from "@/components/site/PageHeader";
import Reveal from "@/components/site/Reveal";
import { CAN_CANNOT, CREDITS, SITE } from "@/lib/content";

export default function AboutPage() {
  return (
    <>
      <PageHeader eyebrow="About" title="About this project"
        subtitle="A capstone project at PES University, built with the Center for Information Security, Forensics and Cyber Resilience." />
      <div className="container-page space-y-16 py-12">
        <Reveal>
          <section className="grid gap-8 lg:grid-cols-2">
            <div>
              <h2 className="text-2xl font-extrabold">Why it exists</h2>
              <p className="mt-3 leading-relaxed text-ink-muted">
                Generated and manipulated media are now easy to make and hard to spot. This tool gives a fast,
                explainable first opinion on whether an image, video or audio clip has been manipulated, and
                shows the measurements behind that opinion so it can be checked rather than trusted blindly.
              </p>
            </div>
            <div>
              <h2 className="text-2xl font-extrabold">{SITE.org}</h2>
              <p className="mt-3 leading-relaxed text-ink-muted">{SITE.address}</p>
            </div>
          </section>
        </Reveal>

        <Reveal>
          <section>
            <h2 className="text-2xl font-extrabold">What this tool can and cannot tell you</h2>
            <div className="mt-6 grid gap-6 md:grid-cols-2">
              <div className="card border-t-4 border-t-verdict-real p-6">
                <h3 className="font-extrabold text-verdict-real">It can</h3>
                <ul className="mt-3 list-disc space-y-2 pl-5 text-sm">{CAN_CANNOT.can.map((c) => <li key={c}>{c}</li>)}</ul>
              </div>
              <div className="card border-t-4 border-t-verdict-fake p-6">
                <h3 className="font-extrabold text-verdict-fake">It cannot</h3>
                <ul className="mt-3 list-disc space-y-2 pl-5 text-sm">{CAN_CANNOT.cannot.map((c) => <li key={c}>{c}</li>)}</ul>
              </div>
            </div>
          </section>
        </Reveal>

        <Reveal>
          <section>
            <h2 className="text-2xl font-extrabold">Credits</h2>
            <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {CREDITS.map((c) => (
                <div key={c.role} className="card p-5">
                  <p className="text-xs font-extrabold uppercase tracking-wider text-brand-orange">{c.role}</p>
                  <p className="mt-2 text-lg font-extrabold">{c.name}</p>
                </div>
              ))}
            </div>
          </section>
        </Reveal>
      </div>
    </>
  );
}
```

- [ ] **Step 7: Lint, build, verify by hand**

Run: `cd frontend && npm run lint && npm run build` → pass.
Check /about (credits: Surya, Taha, Sneha, Taha). Check /admin: log in, the model table works as before (toggle, default, rename, replace, delete on a throwaway test zip only); Report settings loads the current text, preview updates as you type, Save works; saving `Deepfake 🔍` shows the Latin-only error; saving empty text says "Watermark turned off".

- [ ] **Step 8: Commit**

```bash
git add frontend
git commit -m "feat(frontend): about page, restyled admin and watermark settings card" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

When done, reply with: the files you changed, the test/lint/build output (last lines), and the commit hash.
