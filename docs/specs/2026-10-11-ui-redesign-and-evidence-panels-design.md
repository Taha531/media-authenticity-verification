# UI Redesign + Evidence Panels — Design

**Date:** 2026-10-11
**Status:** approved in conversation (sections 1–3); this document is the written spec for review.
**Builds on:** `docs/specs/2026-10-06-media-authenticity-app-design.md` (the app as it stands).
**Who implements:** GitHub Copilot, one pasted brief per task; Claude writes each brief and reviews and
tests each result before the next brief goes out.

---

## 1. Goal

Turn the working-but-plain Media Authenticity Verification app into a presentation-grade website for
the capstone demo:

- ISFCR visual identity, polished CSS, motion, multiple pages (tabs), high interactivity.
- The information depth of Surya's Streamlit app (`Deepfake-Detection/streamlit/app.py`): sampled
  frames, forensic measurements against real-video baselines, frequency maps, a traced explanation,
  and honest model metrics.
- For video uploads, heatmaps: a Grad-CAM overlay showing where the model looked on each face frame,
  plus Surya's temporal-spectral-coherence (TSC) heatmap.

**Success looks like:** an examiner can upload a clip, watch a clear verdict appear, then click
through tabs that show *why*, with every number traceable to a measurement or a results CSV. Nothing
on screen is invented, and every visual says what it is and is not.

### Honesty rules (carried from the existing app and Surya's app)

- No fabricated verdicts, numbers or explanations. Missing evidence is shown as missing, never filled.
- Grad-CAM is labelled as "which regions drove the spatial branch's score", not "where the fake is".
- The TSC map and measurements are labelled as measurements, not model reasoning.
- The models page reports Surya's negative result as-is: the proposed C3 scores lower AUC than the
  B0 baseline.

### Non-goals

- Public deployment (the app stays local for the demo).
- New models or retraining.
- The LMF (landmark) spatial heatmap from Surya's app: it needs 81-point landmarks that uploads do not
  have, so it is out of scope. The About page says so.
- User accounts; the admin password gate stays demo-grade.

---

## 2. Visual system

Taken from isfcr.pes.edu (Wix theme colours and fonts read from its HTML):

| Token | Value | Use |
|---|---|---|
| `navy-900` | `#0E1F58` | hero band, footer, headings |
| `navy-800` | `#112444` | dark surfaces |
| `orange-500` | `#EA7F26` | primary actions, active tab underline, accents |
| `teal-600` | `#2D80A6` | data, charts, links |
| `real` | teal-green (`#2B7A78`, Surya's REAL colour) | REAL verdict |
| `fake` | `#E21F25` | FAKE verdict |
| `uncertain` | amber (`#D97706`) | UNCERTAIN verdict |
| surface | `#F7F7F7` / white | page and card backgrounds (light) |

- **Type:** Nunito Sans (Google Fonts, closest free match to ISFCR's Avenir) for text; a monospace
  (JetBrains Mono) for numbers in tables and readouts.
- **Theme:** light by default with a navy hero band; a dark-mode toggle (tokens redefined under a
  `dark` class). The choice persists in `localStorage`, wrapped in try/catch.
- **Motion:** `motion` (Framer Motion's successor) is the one new dependency. Uses: route
  fade-and-slide transitions, staggered reveal of cards on scroll, hover lift on cards, count-up
  numbers, gauge sweep. Everything honours `prefers-reduced-motion` (animations become instant).
- **Charts:** no chart library. Bar charts are SVG; the TSC heatmap is a `<canvas>`. Both are small
  and fully controllable.

### Logos

The current `frontend/public/pesu.png` (156×148) and `pesu-isfcr.png` (200×120) are low-resolution
with white backgrounds, and the ISFCR one is clipped at the top. Replace both with higher-resolution
originals from pes.edu / isfcr.pes.edu (transparent PNG or SVG where available). If no clean original
can be found, ask Taha for the files rather than tracing or recreating a logo.

Proportion rule: both logos render at the **same height** in the header (48px desktop, 36px mobile)
inside fixed-width slots, so neither dominates. The footer uses white or knocked-out versions on navy
if available; otherwise each logo sits on a white rounded plate.

---

## 3. Site structure

Next.js App Router, one route per tab:

| Route | Page | Contents |
|---|---|---|
| `/` | Home | Navy hero ("Is this media real?") with an animated scan-line motif and the upload zone built in. Three media cards (Video / Image / Audio), each showing its installed default model and live status from `GET /api/models` ("No model installed" when none). A "how it works" strip of four animated steps: upload → route by media type → forensic analysis → verdict + evidence. |
| `/analyze` | Analyze | Upload, progress tracker, result (section 4). Uploading from Home navigates here and starts the analysis. |
| `/models` | Models | One card per installed model (name, media type, accepted formats, what it detects, its limitations). For FSV-Net: metrics from `GET /api/research` (ROC-AUC, balanced accuracy, ECE, Brier — the results files carry no per-model CI, so none is shown), an interactive SVG bar chart comparing B0/C1/C2/C3 with a metric switcher, the ablation table (ΔAUC with its CI and p-value), with the negative result stated plainly, an "honest evaluation" section from Surya's identity-leakage tables (`leakage_cost.csv`, `evaluation_integrity.csv`), and a lightbox gallery of his result figures (`results/visualizations/*.png`). Image and audio cards show only the limitations their handlers state (e.g. image "~72% accurate, AUC 0.80"; audio's validation scope). |
| `/how-it-works` | How it works | Interactive FSV-Net diagram: clicking a branch (Spatial EfficientNet-B0, Frequency, SRM, TSC, LMF) shows what it measures and why it exists. A short glossary: Grad-CAM, TSC, AUC, balanced accuracy, calibration/ECE, uncertain band. |
| `/about` | About | Project purpose, ISFCR, credits, and "What this tool can and cannot tell you" (adapted from Surya's expander). Credits: FSV-Net/DFE video model by Surya Satvik; FreqNet MLP image model and the app by Taha; AASIST v4 audio model by Sneha. Credits live in one constant `CREDITS` in `frontend/lib/content.ts`. |
| `/admin` | Admin | Existing CRUD, restyled. Linked from the footer only, not the main nav. |

**Header:** sticky; becomes frosted (backdrop blur, slight shadow) once scrolled. PESU logo left,
ISFCR logo right, nav tabs centred with an animated orange underline that slides to the active tab.
Below `md`, the tabs collapse into a menu button with a slide-down panel. Dark-mode toggle beside the
right logo.

**Footer:** navy; both logos; the ISFCR address (11th Floor, BE Block, PES University, Bangalore);
quick links (all pages + Admin); © line.

**Layout:** must work at phone width with a 16px side gutter and no horizontal scroll.

---

## 4. Analyze page and result experience

### While analysing

- **Preview** of the chosen file: video thumbnail (first frame via a `<video>` element), the image,
  or an audio waveform drawn from the file with the Web Audio API.
- **Step tracker:** Uploading → Detecting media type → Running model → Building evidence. The backend
  gives no progress events, so steps advance on a timer and the last step completes when the response
  arrives. Labelled "estimated progress".

### Result header

- Large verdict badge (REAL / FAKE / UNCERTAIN) in the verdict colour.
- An animated ring gauge of **P(manipulated)** = `details.p_fake`, with the plugin's real/fake
  thresholds marked on the ring when the plugin provides them (`details.fake_threshold` /
  `real_threshold`, or `details.uncertain_band`). If a plugin gives no `p_fake`, the gauge shows
  `score` and is labelled "model score".
- The plugin's `explanation`, the model name, frames analysed (when present in `details`), and
  time taken (measured in the browser from request to response).
- Buttons: "Download PDF report", "Analyze another".
- Error results (`no_model`, `model_failed`, `unsupported_type`) render as a clear card with the
  backend's message; no gauge, no tabs.

### Result tabs

A tab appears only if its data exists. Order:

1. **Overview** (always): verdict, gauge, explanation, a row of key numbers with count-up
   (p_fake, frames, face ratio, seconds analysed — whichever exist), and a reliability banner when the
   plugin signals low reliability (video: `face_ratio < 0.6`).
2. **Heatmap**: from a `frames` panel. Filmstrip of thumbnails; click one to enlarge it; an
   overlay-opacity slider (0–100%); play/pause to step through frames at ~4 fps; each frame shows its
   timestamp and heat intensity. Caption from the panel.
3. **Frequency evidence**: from a `heatmap` panel. Canvas heatmap (magma-like colour scale with a
   legend); hover readout of x, y and value; axis labels from the panel.
4. **Measurements**: from a `measurements` panel. One row per measurement: name, value, a horizontal
   bar placing the value against the p5–p95 band of real training videos, and the percentile. Rows
   outside the band glow red and carry an ANOMALOUS tag. Hover or tap shows `meaning` and `why`.
5. **Explanation**: from `text` panels. Surya's "why" content and the "what this explanation is and
   is not" note.
6. **Technical** (always): `details` minus `panels` as a key/value table, plus a collapsed raw JSON
   view.

Image and audio results show Overview + Technical now, and gain tabs automatically if their plugins
emit panels later.

### PDF report

Extends `frontend/lib/pdf.ts` (jsPDF, client-side): header with both logos; file name, media type,
model, timestamp; verdict and P(manipulated); explanation; key numbers; the anomalous measurements
(if any); the single highest-intensity Grad-CAM frame with its overlay composited (if any); the
honesty caveat. User files are never uploaded anywhere except the local backend.

**Watermark:** every PDF page carries a diagonal, semi-transparent (≈12% opacity), light-grey text
watermark across the page centre, drawn under the content so it never hides text. The text comes from
`GET /api/settings` → `watermark_text`, fetched when the PDF is generated. Empty text = no watermark.
If the settings request fails, the default text is used, so a report is never produced without the
watermark by accident.

---

## 5. Backend and plugin changes

### 5.1 Panel contract (backward compatible)

`details.panels` is an optional list. Every panel has `type`, `title` and `caption`, plus fields by
type:

```json
{"type": "frames", "title": "...", "caption": "...",
 "frames": [{"t": 0.0, "image": "<base64 jpeg>", "overlay": "<base64 png, RGBA heat layer>",
             "intensity": 0.42}]}

{"type": "heatmap", "title": "...", "caption": "...",
 "z": [[0.1, 0.2], [0.3, 0.4]], "x_label": "radial frequency ring", "y_label": "temporal frequency"}

{"type": "measurements", "title": "...", "caption": "...",
 "items": [{"name": "temporal_whiteness", "value": 0.61, "p5": 0.52, "p95": 0.71,
            "percentile": 63.0, "meaning": "...", "why": "..."}]}

{"type": "text", "title": "...", "caption": "", "paragraphs": ["...", "..."]}
```

- `runner.py` validates panels after the existing decision/score checks. A malformed panel (missing
  `type`/`title`, wrong field types, unknown `type`) is **dropped and logged to stderr**; it never
  fails the analysis. A plugin with no `panels` behaves exactly as today.
- The frontend also ignores unknown panel types.
- `docs/MODEL_PACKAGING_GUIDE.md` and `backend/plugin_template/` document the panel types with one
  example each.

### 5.2 Video plugin evidence (`backend/plugins_src/fsvnet_video/handler.py`)

The verdict path is unchanged. After it, the handler builds evidence; each piece is wrapped so a
failure omits that panel and appends a message to `details.evidence_errors` instead of failing the
verdict.

- **Grad-CAM** (`frames` panel): forward hook on `model.spatial.features` (the last EfficientNet-B0
  conv stage, output `(B·T, 1280, 7, 7)`). One forward and backward pass under `torch.enable_grad()`,
  taking the gradient of the fake-class logit. The hook calls `retain_grad()` on the activation (or
  the spatial parameters get `requires_grad=True`) so a frozen backbone still yields gradients. The
  existing `no_grad` verdict pass stays separate, so the verdict is unaffected. Per frame: channel weights = spatially averaged
  gradients; CAM = ReLU(weighted sum), upsampled to 224×224, normalised **across the clip** (one scale
  for all frames, so intensities are comparable between frames). `image` is the 224px face crop as
  JPEG; `overlay` is the CAM as an RGBA PNG (magma colour map, alpha from CAM value); `intensity` is
  the frame's mean CAM. Timestamps are the sampled frame times.
- **TSC** (`heatmap` panel + `measurements` panel): Surya's `fsvnet.tsc_np.tsc_map_np` and
  `tsc_descriptors_np` on **8 evenly spaced frames** of the face crops, because the reference
  `Deepfake-Detection/results/tsc_descriptors_08f.csv` was built with 8 frames. Percentiles are
  computed against rows with `split == "train"` and `label == 0` (training reals), as Surya's app
  does. `p5`/`p95` come from the same rows. `meaning`/`why` come from Surya's `MEANING` table, copied
  into the handler.
- **Explanation** (`text` panel): Surya's "why" logic. List the measurements outside p5–p95, most
  extreme first, in his wording; if none, his "nothing unusual is not proof of authenticity" text.
- The reference CSV path is passed in the same way as the existing `FSVNET_SRC` /
  `FSVNET_CHECKPOINTS` (a new `FSVNET_RESULTS` env var set by `config.plugin_env()`); missing file →
  TSC measurements omitted with a note.
- Expected cost: a few extra seconds on CPU, well under the 600s plugin timeout. Response size:
  roughly 300–500 KB.

### 5.3 Handler wording fix

In the video handler and the image handler, the UNCERTAIN branch sets `score = max(p_fake, 1 - p_fake)`
(matching the audio handler), and the explanation no longer prints a "certainty" that reads as high
confidence for a near-coin-flip. The image fix means editing `image-model/freqnet-image-plugin.zip`'s
handler and reinstalling through admin (replace zip).

### 5.4 Research endpoint

`GET /api/research` (no auth, read-only) returns:

```json
{"comparison": [...rows of comparison.csv...],
 "ablations":  [...rows of ablations.csv...],
 "calibration": [...rows of calibration.csv...],
 "leakage":    [...rows of comparison/leakage_cost.csv...],
 "integrity":  [...rows of comparison/evaluation_integrity.csv...],
 "figures":    ["roc_pr_calibration.png", "..."]}
```

`GET /api/research/figures/{name}` serves one PNG from `results/visualizations/`. Only a bare file
name that appears in that directory's `*.png` listing is served (no path segments, no traversal);
anything else → 404.

Read with the stdlib `csv` module from the `FSVNET_RESULTS` directory, numbers converted to floats
where they parse. Missing files → that key is an empty list. The models page hides any section whose
list is empty.

### 5.5 App settings (PDF watermark)

- Stored in `backend/models/settings.json` beside `registry.json` (plugin files already live on local
  disk; Supabase still holds only model metadata). Missing file → defaults.
- One setting for now: `watermark_text`, default
  `"PESU C-ISFCR · Media Authenticity Verification"`. Plain text, trimmed, at most 80 characters;
  empty string allowed (turns the watermark off).
- `GET /api/settings` (no auth) → `{"watermark_text": "..."}`.
- `PUT /api/settings` (requires `X-Admin-Password`, same check as model CRUD) with
  `{"watermark_text": "..."}` → saved and echoed back. Over 80 characters, a non-string, or
  characters the PDF's built-in fonts cannot draw (anything outside Latin-1, e.g. emoji or Kannada)
  → 422 with a message saying so, so the admin never saves a watermark that prints as garbage.
- Admin page gets a **Report settings** card: text field with a live preview of the watermark on a
  mock page, character counter, Save button, success/error toast.

---

## 6. Testing and verification

- **Backend (pytest):**
  - runner keeps valid panels and drops malformed ones without failing the result;
  - `/api/research` returns the three keys, and empty lists when the directory is missing;
  - `/api/settings`: GET returns the default when no file exists; PUT without or with a wrong
    password → 401; PUT with 81 characters → 422; a valid PUT persists across a fresh app instance;
  - video handler (skip-guarded on weights and a demo clip being present): panels exist; number of
    frames in the `frames` panel equals `details.frames`; every percentile is within 0–100; the
    verdict and `p_fake` are identical to a run with evidence disabled.
  - Existing 25 tests still pass.
- **Frontend:** `npm run build` and `npm run lint` pass.
- **Manual (Claude, in the browser) after each frontend brief:** every page at desktop and phone
  width; dark mode; reduced motion; a real demo clip through every result tab; an image and an audio
  file; the error card (e.g. an unsupported `.txt` upload); the PDF opens and contains the listed
  sections.

---

## 7. Work breakdown (one Copilot brief each, in order)

1. Backend: panel contract and validation in the runner; packaging guide and template docs.
2. Backend: video plugin evidence (Grad-CAM, TSC map, measurements, explanation) + `FSVNET_RESULTS`.
3. Backend: handler wording fix (video now; image zip edit + reinstall).
4. Backend: `GET /api/research` and `GET`/`PUT /api/settings` (watermark).
5. Frontend: design tokens, fonts, `motion`, dark mode, Header, Footer, logos, nav, page transitions.
6. Frontend: Analyze page (preview, step tracker, result header, error card) — built before Home so Home can hand uploads to it.
7. Frontend: Home page.
8. Frontend: result tabs part 1 (tab shell, Overview, Technical).
9. Frontend: result tabs part 2 (Heatmap, Frequency evidence, Measurements, Explanation).
10. Frontend: Models + How it works.
11. Frontend: About + Admin restyle + Report settings card (watermark).
12. Frontend: PDF report update + watermark.
