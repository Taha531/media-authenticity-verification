# Test checklist — UI redesign + evidence panels

Run these, then send back the result of each section (pass, or the failing output / a screenshot).

Start the app first (two terminals):

```powershell
cd backend;  .venv/Scripts/python.exe -m uvicorn app.main:app --port 8000
cd frontend; npm run dev
```

Open http://localhost:3000.

---

## A. Automated tests (backend)

```powershell
cd backend
.venv/Scripts/python.exe -m pytest -q
```

Expected: all pass (about 45 tests, 0 failures; the video tests take 1–2 minutes on CPU).

## B. Automated checks (frontend)

```powershell
cd frontend
npm run lint
npm run build
```

Expected: lint prints no errors; build ends with the route list (`/`, `/about`, `/admin`, `/analyze`, `/how-it-works`, `/models`).

---

## C. Look and navigation (every page)

1. Header: PES University logo left, PESU ISFCR logo right, same height. Do they look balanced? If one looks too big or small, say which.
2. Click each tab (Home, Analyze, Models, How it works, About): the orange underline slides to the active tab and the page fades in.
3. Scroll down: the header becomes frosted/translucent.
4. Moon/sun button: switches dark mode; reload the page, the choice stays.
5. Narrow the browser to phone width (or DevTools → device toolbar, 360px): the menu button appears and opens the tabs; no sideways scrolling on any page.
6. Footer: both logos visible on white plates, address, links, Admin link.

## D. Home page

1. Hero: "Is this media real?", slow orange scan line moving down, upload box on the right.
2. Three cards (Video, Image, Audio) each show the installed model name in green.
3. Stop the backend and reload: an amber "server is not reachable" note appears. Restart the backend.
4. Drop a file on the hero upload box: you land on /analyze and analysis starts.

## E. Analyze — video (the main demo)

Use a clip from `Deepfake-Detection/demo_clips/real/` and one from `demo_clips/fake/` (if present).

1. Preview plays; the overall bar and each step's own bar fill from 0% upward; at the end every bar reaches 100% before the result appears.
2. While it runs, try dropping another file: the upload box is disabled.
3. Result: verdict badge, ring gauge animates to P(manipulated) with two small tick marks (the undecided band), explanation, model, frames analysed, time taken.
4. Tabs in this order: Overview, Heatmap, Frequency evidence, Measurements, Explanation, Technical.
5. **Overview:** numbers count up (P(manipulated), frames, frames with a face).
6. **Heatmap:** opens on the hottest frame; opacity slider fades the heat; Play cycles frames; clicking a filmstrip thumbnail selects it; caption says it shows influence, not proof.
7. **Frequency evidence:** hovering the map shows ring / temporal bin / value.
8. **Measurements:** anomalous rows first with a red glow and ANOMALOUS tag; clicking `temporal_whiteness` (or another with a meaning) expands an explanation.
9. **Explanation:** first line names the verdict and percentage; lists anomalies or says "not proof of authenticity".
10. **Technical:** key/value table; "Raw JSON response" opens.

## F. Analyze — image, audio, errors

1. Image (`Deepfake-Detection/seedance_segments/seg00_frame0.jpg`): result shows; only Overview + Technical tabs. An UNCERTAIN image result should show a certainty near 50%, not 95%.
2. Audio (any `.wav`/`.mp3` with speech): waveform drawn in the preview; Overview shows "Seconds analysed", "Clip length" and a Limitations paragraph.
3. Upload a `.txt` file: "Unsupported file type" card.
4. Stop the backend, upload anything: "Analysis server unreachable" card.

## G. PDF report

1. On a video result click "Download PDF report". Check: faint diagonal watermark on every page **under** the text; both logos; coloured verdict box + P(manipulated); file details incl. time taken; explanation; anomalous measurements; a grid of up to 8 Grad-CAM heatmap frames (strongest outlined orange); caveat at the end.
1. On an image result, the PDF includes the uploaded image itself.
2. Download one for an audio result: no measurement or frame sections, no errors.

## H. Admin + watermark

1. Footer → Admin, enter the password from `backend/.env`.
2. Model table: all three models listed (video, image, audio), each default.
3. Report settings card: shows the current watermark; preview updates as you type.
4. Change it to `CONFIDENTIAL - CAPSTONE DEMO`, Save → "Watermark saved." Download a new PDF → new text.
5. Type `Deepfake 🔍`, Save → red "Latin characters only" style error, not saved.
6. Clear the box, Save → "Watermark turned off." New PDF has no watermark. Set it back afterwards.

## I. Models page + How it works

1. /models: three installed-model cards with limitations.
2. Chart: switch metric (ROC-AUC / Balanced accuracy / ECE / Brier); bars animate; C3 is orange, B0 navy.
3. Orange callout: C3 ROC-AUC 0.631 is below B0's 0.741 (the honest negative result).
4. Ablation table, identity-leakage tables, 10 figures; clicking a figure opens it large; Escape / click outside / Close all close it.
5. /how-it-works: clicking each branch (Spatial, Frequency, SRM, TSC, LMF) changes the side panel; LMF shows "off for uploads"; glossary items expand.

## J. About

Project guide card (Ms Preet Kanwal) and four team cards (Sneha Verma, Suraj Singh, Surya Satvik, Taha Hussain). With no photos yet each shows initials; after adding photos to `frontend/public/team/` they show the photo.

---

### Note: Supabase

`backend/.env` now has Supabase keys, so model metadata lives in Supabase. The three existing models were copied there from the local registry on 2026-10-11. If the site ever shows "No model installed", check the Supabase `models` table first.
