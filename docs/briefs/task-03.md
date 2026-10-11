# Copilot brief 3 of 12: Image handler wording fix (repackage + reinstall)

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

### Task 3: Image handler wording fix (repackage + reinstall)

The video handler's UNCERTAIN score was already fixed in Task 2 (`_verdict`). This task fixes Taha's FreqNet image package, which reports a high "certainty" for a near coin-flip (p_fake 0.53 → "certainty 0.95").

**Files:**
- Modify (inside the zip): `image-model/freqnet-image-plugin.zip` → produces `image-model/freqnet-image-plugin-v1.1.zip`
- Modify: `backend/plugin_template/handler.py`, `docs/MODEL_PACKAGING_GUIDE.md` (section 3.3)
- No new test file: `image-model/` is not under test; verified with a direct plugin run.

**Interfaces:**
- Consumes: `Registry.update_zip(model_id, zip_path)` (existing); installed image model id `freqnet-mlp-image-deepfake-detector`.
- Produces: image handler where UNCERTAIN gives `score = max(p_fake, 1 - p_fake)` and the explanation does not print a certainty for UNCERTAIN.

- [ ] **Step 1: Unpack to a work folder**

Run (PowerShell, from repo root):

```powershell
Expand-Archive -Force image-model/freqnet-image-plugin.zip image-model/v1.1
```

- [ ] **Step 2: Edit `image-model/v1.1/handler.py`**

Replace:

```python
    else:
        decision, score = "UNCERTAIN", 1.0 - abs(p_fake - 0.5) * 2.0

    explanation = (
        f"Frequency-domain forensic classifier (whole-image DCT, radial FFT "
        f"falloff, and LBP texture over a 256px JPEG-normalised image) assigned a "
        f"manipulation probability of {p_fake:.2f}. Verdict: {decision} "
        f"(certainty {score:.2f}). This detector is ~72% accurate (AUC 0.80); "
        f"treat it as an indicator, not proof."
    )
```

with:

```python
    else:
        # a near coin-flip must not read as high certainty
        decision, score = "UNCERTAIN", max(p_fake, 1.0 - p_fake)

    verdict_txt = (
        f"Verdict: UNCERTAIN: the probability sits inside the undecided band "
        f"({REAL_AT:.2f}–{FAKE_AT:.2f}), so no side is claimed."
        if decision == "UNCERTAIN" else
        f"Verdict: {decision} (certainty {score:.2f})."
    )
    explanation = (
        f"Frequency-domain forensic classifier (whole-image DCT, radial FFT "
        f"falloff, and LBP texture over a 256px JPEG-normalised image) assigned a "
        f"manipulation probability of {p_fake:.2f}. {verdict_txt} This detector is "
        f"~72% accurate (AUC 0.80); treat it as an indicator, not proof."
    )
```

In `image-model/v1.1/manifest.json` change `"version": "1.0"` to `"version": "1.1"`.

- [ ] **Step 3: Re-zip with the files at the zip root**

```powershell
Compress-Archive -Force -Path image-model/v1.1/* -DestinationPath image-model/freqnet-image-plugin-v1.1.zip
```

- [ ] **Step 4: Verify the handler directly before installing**

```powershell
Remove-Item -Recurse -Force image-model/check -ErrorAction SilentlyContinue
Expand-Archive image-model/freqnet-image-plugin-v1.1.zip image-model/check
cd backend
.venv/Scripts/python.exe -m app.run_plugin ../image-model/check ../Deepfake-Detection/seedance_segments/seg00_frame8.jpg
cd ..
```

Expected: JSON with `"decision": "UNCERTAIN"`, `"score": 0.525` (was 0.95), and an explanation containing `undecided band` and no `certainty`.

- [ ] **Step 5: Install over the existing image model**

```powershell
cd backend
.venv/Scripts/python.exe -c "from pathlib import Path; from app.config import settings; from app.registry import Registry; from app.store import get_store; print(Registry(get_store(), settings.plugins_root / 'plugins').update_zip('freqnet-mlp-image-deepfake-detector', Path('../image-model/freqnet-image-plugin-v1.1.zip')))"
cd ..
Remove-Item -Recurse -Force image-model/v1.1, image-model/check
```

Expected: `{'id': 'freqnet-mlp-image-deepfake-detector', 'media_type': 'image'}`.

- [ ] **Step 6: Fix the plugin template and guide so new plugins don't copy the old formula**

In `backend/plugin_template/handler.py` replace

```python
        decision, score = "UNCERTAIN", 1.0 - abs(p - 0.5) * 2
```

with

```python
        decision, score = "UNCERTAIN", max(p, 1.0 - p)   # near coin-flip stays near 0.5
```

In `docs/MODEL_PACKAGING_GUIDE.md`, section 3.3, replace

```
  FAKE and `score = 1 - p_fake` when decision is REAL. Make it monotonic and
  honest; do not inflate.
```

with

```
  FAKE and `score = 1 - p_fake` when decision is REAL. For UNCERTAIN use
  `score = max(p_fake, 1 - p_fake)`, so a near coin-flip reads near 0.5 and never
  as high certainty. Make it monotonic and honest; do not inflate.
```

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_template.py -q` → pass.

- [ ] **Step 7: Commit the repo changes**

`image-model/` is outside version control; only the template and guide are committed. Put the before/after image score from Step 4 in your report.

```bash
git add backend/plugin_template/handler.py docs/MODEL_PACKAGING_GUIDE.md
git commit -m "fix: UNCERTAIN score is max(p, 1-p) in the plugin template and guide" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

When done, reply with: the files you changed, the test/lint/build output (last lines), and the commit hash.
