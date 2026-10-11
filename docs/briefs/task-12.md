# Copilot brief 12 of 12: PDF report — new layout, evidence, watermark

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

### Task 12: PDF report — new layout, evidence, watermark

**Files:**
- Modify: `frontend/lib/pdf.ts` (rewrite)
- Modify: `frontend/components/analyze/ResultHeader.tsx` (pass `elapsedMs`)
- Delete: `frontend/public/pesu.png`, `frontend/public/pesu-isfcr.png`

**Interfaces:**
- Consumes: `AnalyzeSuccess`, `getSettings`, `DEFAULT_WATERMARK` (Task 11); `findPanel`, `isAnomalous` (Task 8); `gaugeValue` (Task 6); `BRAND` (Task 5).
- Produces: `downloadReportPdf(result: AnalyzeSuccess, fileName: string, elapsedMs?: number): Promise<void>`.

- [ ] **Step 1: Rewrite `frontend/lib/pdf.ts`**

```ts
import { GState, jsPDF } from "jspdf";
import { DEFAULT_WATERMARK, getSettings, type AnalyzeSuccess } from "@/lib/api";
import { BRAND } from "@/lib/content";
import { findPanel, isAnomalous } from "@/lib/panels";
import { gaugeValue } from "@/lib/result";

const PAGE_W = 595;
const PAGE_H = 842;
const MARGIN = 48;
const BOTTOM = PAGE_H - 60;

/** Load an image as a data URL + natural size. Never throws. */
async function loadImage(src: string) {
  try {
    const res = await fetch(src);
    if (!res.ok) return null;
    const blob = await res.blob();
    const dataUrl = await new Promise<string>((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => resolve(r.result as string);
      r.onerror = () => reject(r.error);
      r.readAsDataURL(blob);
    });
    const size = await new Promise<{ w: number; h: number }>((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve({ w: img.naturalWidth, h: img.naturalHeight });
      img.onerror = () => reject(new Error("decode failed"));
      img.src = dataUrl;
    });
    return { dataUrl, ...size };
  } catch {
    return null;
  }
}

/** Server watermark; the default if the server can't be reached. Empty string = off. */
async function watermarkText(): Promise<string> {
  try {
    return (await getSettings()).watermark_text.trim();
  } catch {
    return DEFAULT_WATERMARK;
  }
}

function drawWatermark(doc: jsPDF, text: string) {
  if (!text) return;
  const angle = 35;
  const rad = (angle * Math.PI) / 180;
  const diag = Math.hypot(PAGE_W, PAGE_H);
  const size = Math.min(44, (0.75 * diag) / Math.max(doc.getStringUnitWidth(text), 1));
  doc.saveGraphicsState();
  doc.setGState(new GState({ opacity: 0.12 }));
  doc.setFont("helvetica", "bold").setFontSize(size).setTextColor(90);
  const w = doc.getTextWidth(text);
  // start point chosen so the rotated text is centred on the page
  const x = PAGE_W / 2 - (w / 2) * Math.cos(rad);
  const y = PAGE_H / 2 + (w / 2) * Math.sin(rad);
  doc.text(text, x, y, { angle });
  doc.restoreGraphicsState();
  doc.setFont("helvetica", "normal").setTextColor(0);
}

/** Composite a Grad-CAM frame (face + heat overlay) into one JPEG data URL. */
async function compositeFrame(image: string, overlay: string): Promise<string | null> {
  try {
    const load = (src: string) => new Promise<HTMLImageElement>((resolve, reject) => {
      const i = new Image();
      i.onload = () => resolve(i);
      i.onerror = () => reject(new Error("decode failed"));
      i.src = src;
    });
    const [base, heat] = await Promise.all([
      load(`data:image/jpeg;base64,${image}`),
      load(`data:image/png;base64,${overlay}`),
    ]);
    const c = document.createElement("canvas");
    c.width = base.naturalWidth;
    c.height = base.naturalHeight;
    const g = c.getContext("2d");
    if (!g) return null;
    g.drawImage(base, 0, 0);
    g.globalAlpha = 0.65;
    g.drawImage(heat, 0, 0, c.width, c.height);
    return c.toDataURL("image/jpeg", 0.9);
  } catch {
    return null;
  }
}

export async function downloadReportPdf(result: AnalyzeSuccess, fileName: string, elapsedMs?: number) {
  const doc = new jsPDF({ unit: "pt", format: "a4" });
  const [wm, pes, isfcr] = await Promise.all([
    watermarkText(), loadImage(BRAND.pes.src), loadImage(BRAND.isfcr.src),
  ]);
  let y = MARGIN;

  drawWatermark(doc, wm);                     // first, so content draws over it
  const ensure = (h: number) => {
    if (y + h <= BOTTOM) return;
    doc.addPage();
    drawWatermark(doc, wm);
    y = MARGIN;
  };

  // --- header: both logos at one height ---
  const logoH = 40;
  if (pes) doc.addImage(pes.dataUrl, "PNG", MARGIN, y, (pes.w / pes.h) * logoH, logoH);
  if (isfcr) {
    const w = (isfcr.w / isfcr.h) * logoH;
    doc.addImage(isfcr.dataUrl, "PNG", PAGE_W - MARGIN - w, y, w, logoH);
  }
  y += logoH + 24;
  doc.setFont("helvetica", "bold").setFontSize(18).setTextColor(14, 31, 88);
  doc.text("Media Authenticity Report", MARGIN, y);
  y += 16;
  doc.setFont("helvetica", "normal").setFontSize(10).setTextColor(110);
  doc.text(`PESU C-ISFCR · generated ${new Date().toLocaleString()}`, MARGIN, y);
  y += 26;

  const row = (label: string, value: string) => {
    ensure(20);
    doc.setFontSize(10).setTextColor(110).text(label, MARGIN, y);
    doc.setFontSize(11).setTextColor(0).text(value, MARGIN + 130, y);
    y += 18;
  };
  const heading = (t: string) => {
    ensure(34);
    y += 8;
    doc.setFont("helvetica", "bold").setFontSize(12).setTextColor(14, 31, 88).text(t, MARGIN, y);
    doc.setFont("helvetica", "normal").setTextColor(0);
    y += 16;
  };
  const para = (t: string, size = 10.5) => {
    doc.setFontSize(size);
    for (const line of doc.splitTextToSize(t, PAGE_W - MARGIN * 2) as string[]) {
      ensure(15);
      doc.text(line, MARGIN, y);
      y += 14;
    }
  };

  // --- verdict ---
  const g = gaugeValue(result);
  const color: Record<string, [number, number, number]> = {
    REAL: [43, 122, 120], FAKE: [226, 31, 37], UNCERTAIN: [217, 119, 6],
  };
  doc.setFillColor(...color[result.decision]);
  doc.roundedRect(MARGIN, y - 4, 150, 34, 6, 6, "F");
  doc.setFont("helvetica", "bold").setFontSize(16).setTextColor(255);
  doc.text(result.decision, MARGIN + 75, y + 18, { align: "center" });
  doc.setTextColor(0).setFontSize(14);
  doc.text(`${g.label}: ${Math.round(g.value * 100)}%`, MARGIN + 170, y + 18);
  doc.setFont("helvetica", "normal");
  y += 50;

  heading("File");
  row("File", fileName);
  row("Media type", result.media_type);
  row("Model", result.model);
  if (typeof elapsedMs === "number") row("Time taken", `${(elapsedMs / 1000).toFixed(1)} s`);
  const d = result.details ?? {};
  if (typeof d.frames === "number") row("Frames analysed", String(d.frames));
  if (typeof d.face_ratio === "number") row("Frames with a face", `${Math.round(d.face_ratio * 100)}%`);

  heading("Explanation");
  para(result.explanation);

  const meas = findPanel(d, "measurements");
  const anomalies = meas?.items.filter(isAnomalous) ?? [];
  if (meas) {
    heading("Anomalous measurements");
    if (anomalies.length === 0) {
      para("None: every measurement fell inside the 5th–95th percentile range of real training videos.");
    }
    for (const a of anomalies) {
      para(`${a.name} = ${a.value.toFixed(4)}  (${a.percentile?.toFixed(0) ?? "?"}th percentile; real range ${a.p5?.toFixed(4)} to ${a.p95?.toFixed(4)})`);
    }
  }

  const frames = findPanel(d, "frames");
  if (frames && frames.frames.length) {
    const top = frames.frames.reduce((b, f) => (f.intensity > b.intensity ? f : b));
    const img = await compositeFrame(top.image, top.overlay);
    if (img) {
      heading("Strongest Grad-CAM frame");
      ensure(200);
      doc.addImage(img, "JPEG", MARGIN, y, 180, 180);
      doc.setFontSize(9).setTextColor(110);
      const note = doc.splitTextToSize(
        `Frame at ${top.t !== null ? top.t.toFixed(2) + " s" : "unknown time"}. Brighter regions drove the spatial branch's FAKE score most. This shows influence, not proof of manipulation.`,
        PAGE_W - MARGIN * 2 - 200) as string[];
      doc.text(note, MARGIN + 196, y + 12);
      doc.setTextColor(0);
      y += 196;
    }
  }

  heading("Caveat");
  para("The percentage is the model's probability of manipulation for this input, not a certainty. A low score means no evidence of the artefacts this model measures; it is not a certificate of authenticity.", 9.5);

  const stem = fileName.replace(/\.[^./\\]+$/, "") || "report";
  doc.save(`authenticity-report-${stem}.pdf`);
}
```

- [ ] **Step 2: Pass the elapsed time from the result header**

In `frontend/components/analyze/ResultHeader.tsx` change

```tsx
onClick={() => void downloadReportPdf(result, fileName)}
```

to

```tsx
onClick={() => void downloadReportPdf(result, fileName, elapsedMs)}
```

- [ ] **Step 3: Remove the old logo files**

Delete `frontend/public/pesu.png` and `frontend/public/pesu-isfcr.png`. Then confirm nothing references them:

Run: `cd frontend && git grep -n "pesu.png\|/pesu-isfcr.png" -- . ":!public"`
Expected: no output.

- [ ] **Step 4: Lint, build, verify by hand**

Run: `cd frontend && npm run lint && npm run build` → pass.
Download a PDF for a video result and check: watermark text from admin settings appears faintly and diagonally on every page, under the text; both logos at one height; verdict badge and P(manipulated); file rows incl. time taken; explanation; anomalous measurements; the strongest Grad-CAM frame with the heat composited. Set the watermark to empty in admin → new PDF has none. Stop the backend after loading a result, download again → the default watermark is used. Download for an audio result → no measurement/frame sections, no errors.

- [ ] **Step 5: Commit**

```bash
git add frontend
git commit -m "feat(frontend): PDF report with verdict, evidence, Grad-CAM frame and admin-set watermark" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

When done, reply with: the files you changed, the test/lint/build output (last lines), and the commit hash.
