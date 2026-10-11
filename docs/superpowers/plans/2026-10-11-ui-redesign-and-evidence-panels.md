# UI Redesign + Evidence Panels Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **Execution mode chosen by Taha: GitHub Copilot via pasted briefs.** Each task below is one brief.
> Paste **"Global Constraints" + one task** into Copilot Chat (agent mode), let it finish, then hand
> back to Claude, who reviews and tests the result before the next brief goes out. Do tasks in order.

**Goal:** Turn the working Media Authenticity Verification app into a presentation-grade, ISFCR-branded, multi-page website whose video results include Grad-CAM heatmaps, Surya's TSC frequency map and percentile-ranked forensic measurements, plus an admin-editable PDF watermark.

**Architecture:** Plugins may now return typed evidence `panels` inside `details` (`frames`, `heatmap`, `measurements`, `text`); the backend validates and drops malformed ones, and the frontend renders each panel type as a result tab. The FSV-Net video plugin produces those panels in a separate module (`fsv_evidence.py`) after its unchanged verdict path. Two small read-only/admin endpoints add research data (`/api/research`) and app settings (`/api/settings`). The Next.js frontend is rebuilt around an ISFCR design system with one route per tab.

**Tech Stack:** FastAPI + Python 3.12 (backend venv at `backend/.venv`), PyTorch CPU, numpy, Pillow; Next.js 16.3.8 App Router + React 19 + Tailwind CSS v4 + `motion` 13.5.1 + jsPDF 2.5.2.

**Spec:** `docs/specs/2026-10-11-ui-redesign-and-evidence-panels-design.md`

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

## Review Focus

1. **NaN / Infinity inside a plugin's panels** (e.g. a measurement divides by zero): the browser can't parse `NaN`, and Starlette's `JSONResponse` raises on it, so the whole analysis would 500. Expected: the bad panel is dropped, the verdict still shows. → test in Task 1.
2. **Very short video (fewer than 8 decodable frames)**: TSC percentiles would compare a 3-frame measurement with an 8-frame reference. Expected: the TSC heatmap still shows, the measurements panel is omitted with a note in `evidence_errors`. → test in Task 2.
3. **Watermark text with characters the PDF fonts can't draw** (emoji, Kannada, Chinese): expected 422 with a clear message, never a garbled PDF. → test in Task 4.
4. **Result without `p_fake`** (a future plugin, or an older one): expected the gauge falls back to `score`, labelled "model score", and no threshold marks. → manual check in Task 6 with a fake result.
5. **Second upload while an analysis is running**: expected the upload zone is disabled until the first finishes; no interleaved results. → manual check in Task 6.

## File map

Backend (`backend/`):
- `app/panels.py` (new) — validates `details.panels`, drops malformed panels.
- `app/runner.py` (modify) — calls `clean_panels`.
- `app/config.py` (modify) — `results_dir` + `FSVNET_RESULTS` in `plugin_env()`.
- `app/research.py` (new) — reads Surya's result CSVs + figure list.
- `app/app_settings.py` (new) — load/save `models/settings.json` (watermark).
- `app/main.py` (modify) — `/api/research`, `/api/research/figures/{name}`, `/api/settings`.
- `plugins_src/fsvnet_video/fsv_evidence.py` (new) — Grad-CAM, TSC, measurements, explanation panels.
- `plugins_src/fsvnet_video/handler.py` (modify) — timestamps, verdict helper, evidence wiring.
- `scripts/install_builtin.py` (modify) — `--replace MODEL_ID`.
- `.env.example` (modify) — `FSVNET_RESULTS`.
- Tests (new): `tests/test_panels.py`, `tests/test_fsv_evidence.py`, `tests/test_research_settings.py`; (modify) `tests/test_fsvnet_handler.py`.
- Docs (modify): `docs/MODEL_PACKAGING_GUIDE.md`, `backend/plugin_template/handler.py`.

Frontend (`frontend/`):
- `app/globals.css`, `app/layout.tsx`, `app/template.tsx` (new), `app/providers.tsx` (new).
- `components/site/` (new): `Header.tsx`, `Footer.tsx`, `ThemeToggle.tsx`, `PageHeader.tsx`, `Reveal.tsx`.
- `components/ui/` (new): `Gauge.tsx`, `CountUp.tsx`.
- `components/UploadZone.tsx` (restyle).
- `components/analyze/` (new): `FilePreview.tsx`, `StepTracker.tsx`, `ResultHeader.tsx`, `ErrorCard.tsx`.
- `components/result/` (new): `ResultTabs.tsx`, `OverviewTab.tsx`, `TechnicalTab.tsx`, `HeatmapTab.tsx`, `FrequencyTab.tsx`, `MeasurementsTab.tsx`, `ExplanationTab.tsx`.
- `components/models/` (new): `MetricChart.tsx`, `FigureGallery.tsx`.
- `components/how/ArchitectureDiagram.tsx` (new).
- `components/admin/WatermarkCard.tsx` (new); `components/ModelTable.tsx` (restyle).
- `lib/content.ts`, `lib/panels.ts`, `lib/result.ts`, `lib/colormap.ts`, `lib/pendingUpload.ts` (new); `lib/api.ts`, `lib/pdf.ts` (modify).
- Pages: `app/page.tsx`, `app/analyze/page.tsx`, `app/models/page.tsx`, `app/how-it-works/page.tsx`, `app/about/page.tsx`, `app/admin/page.tsx`.
- Assets: `public/brand/pesu-university.png`, `public/brand/pesu-isfcr.png`, `public/brand/hex-mesh.png` (new); delete `public/pesu.png`, `public/pesu-isfcr.png` in Task 12.
- Delete: `components/Header.tsx`, `components/Footer.tsx` (Task 5), `components/ResultCard.tsx` (Task 6).

---

### Task 1: Panel contract — validation in the runner + docs

**Files:**
- Create: `backend/app/panels.py`
- Modify: `backend/app/runner.py` (function `_validate`)
- Modify: `docs/MODEL_PACKAGING_GUIDE.md` (section 3.3), `backend/plugin_template/handler.py` (docstring/comment only)
- Test: `backend/tests/test_panels.py`

**Interfaces:**
- Produces: `clean_panels(details: dict) -> None` — mutates `details` in place: keeps valid panels, drops malformed ones (logged to stderr), removes `details["panels"]` entirely if it is not a list. Panel shapes (later tasks rely on these exact keys):
  - `{"type": "frames", "title": str, "caption": str, "frames": [{"t": float | None, "image": str, "overlay": str, "intensity": float}]}` — `image` = base64 JPEG (no `data:` prefix), `overlay` = base64 RGBA PNG.
  - `{"type": "heatmap", "title": str, "caption": str, "z": list[list[float]] (rectangular, non-empty), "x_label": str, "y_label": str}`
  - `{"type": "measurements", "title": str, "caption": str, "items": [{"name": str, "value": float, "p5": float | None, "p95": float | None, "percentile": float | None, "meaning": str, "why": str}]}`
  - `{"type": "text", "title": str, "caption": str, "paragraphs": list[str]}`
  - All numbers must be finite (no NaN/Infinity). `caption` may be omitted (treated as `""`).

- [ ] **Step 1: Write the failing tests**

Create `backend/tests/test_panels.py`:

```python
import json
from pathlib import Path

from app.panels import clean_panels
from app.runner import run_plugin

FRAMES = {"type": "frames", "title": "Grad-CAM", "caption": "c",
          "frames": [{"t": 0.5, "image": "aGk=", "overlay": "aGk=", "intensity": 0.3},
                     {"t": None, "image": "aGk=", "overlay": "aGk=", "intensity": 0.0}]}
HEAT = {"type": "heatmap", "title": "TSC", "caption": "c",
        "z": [[0.1, 0.2], [0.3, 0.4]], "x_label": "x", "y_label": "y"}
MEAS = {"type": "measurements", "title": "M", "caption": "c",
        "items": [{"name": "a", "value": 1.0, "p5": 0.5, "p95": 2.0, "percentile": 40.0,
                   "meaning": "m", "why": "w"},
                  {"name": "b", "value": 2.0, "p5": None, "p95": None, "percentile": None,
                   "meaning": "", "why": ""}]}
TEXT = {"type": "text", "title": "Why", "paragraphs": ["one", "two"]}


def test_valid_panels_are_kept_in_order():
    d = {"panels": [FRAMES, HEAT, MEAS, TEXT]}
    clean_panels(d)
    assert [p["type"] for p in d["panels"]] == ["frames", "heatmap", "measurements", "text"]


def test_no_panels_key_is_left_alone():
    d = {"p_fake": 0.4}
    clean_panels(d)
    assert d == {"p_fake": 0.4}


def test_non_list_panels_removed():
    d = {"panels": "oops"}
    clean_panels(d)
    assert "panels" not in d


def test_malformed_panels_dropped_valid_kept(capsys):
    bad = [
        {"type": "mystery", "title": "?"},                                  # unknown type
        {"type": "text", "paragraphs": ["x"]},                              # no title
        {"type": "heatmap", "title": "t", "z": [[1, 2], [3]], "x_label": "x", "y_label": "y"},  # ragged
        {"type": "heatmap", "title": "t", "z": [], "x_label": "x", "y_label": "y"},             # empty
        {"type": "frames", "title": "t", "frames": [{"image": "a", "overlay": "b"}]},          # no intensity
        {"type": "measurements", "title": "t", "items": [{"name": "a", "value": "1"}]},        # str value
        "not a dict",
    ]
    d = {"panels": bad + [TEXT]}
    clean_panels(d)
    assert d["panels"] == [TEXT]
    assert "dropped" in capsys.readouterr().err


def test_non_finite_numbers_are_rejected():
    nan_heat = dict(HEAT, z=[[float("nan"), 1.0]])
    inf_meas = dict(MEAS, items=[dict(MEAS["items"][0], value=float("inf"))])
    bool_frames = dict(FRAMES, frames=[dict(FRAMES["frames"][0], intensity=True)])
    d = {"panels": [nan_heat, inf_meas, bool_frames]}
    clean_panels(d)
    assert d["panels"] == []


def _plugin(dirpath: Path, handler_src: str):
    dirpath.mkdir(parents=True, exist_ok=True)
    (dirpath / "manifest.json").write_text(json.dumps(
        {"name": "t", "version": "1.0", "media_type": "image", "accepts": [".png"],
         "entrypoint": "handler.py:predict", "weights": "w.bin"}), encoding="utf-8")
    (dirpath / "handler.py").write_text(handler_src, encoding="utf-8")
    (dirpath / "w.bin").write_bytes(b"\x00")


def test_runner_drops_nan_panel_but_keeps_verdict(tmp_path):
    # Review Focus 1: a NaN inside a panel must not break the analysis
    _plugin(tmp_path / "p", (
        "def predict(file_path, weights_path):\n"
        "    return {'decision': 'FAKE', 'score': 0.8, 'explanation': 'e',\n"
        "            'details': {'panels': [\n"
        "                {'type': 'text', 'title': 'ok', 'paragraphs': ['fine']},\n"
        "                {'type': 'heatmap', 'title': 'bad', 'z': [[float('nan')]],\n"
        "                 'x_label': 'x', 'y_label': 'y'}]}}\n"))
    out = run_plugin(tmp_path / "p", tmp_path / "any.png")
    assert out["decision"] == "FAKE"
    assert [p["title"] for p in out["details"]["panels"]] == ["ok"]
    json.dumps(out, allow_nan=False)   # must be strictly serialisable
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_panels.py -q`
Expected: FAIL / ERROR with `ModuleNotFoundError: No module named 'app.panels'`.

- [ ] **Step 3: Implement `backend/app/panels.py`**

```python
"""Validate the optional `details.panels` list a plugin may return.

A malformed panel is dropped and logged to stderr. It never fails the analysis:
evidence is optional, the verdict is not."""
from __future__ import annotations

import math
import sys


def _num(x) -> bool:
    return (isinstance(x, (int, float)) and not isinstance(x, bool)
            and math.isfinite(x))


def _opt_num(x) -> bool:
    return x is None or _num(x)


def _ok_frames(p: dict) -> bool:
    fr = p.get("frames")
    return isinstance(fr, list) and len(fr) > 0 and all(
        isinstance(f, dict)
        and isinstance(f.get("image"), str)
        and isinstance(f.get("overlay"), str)
        and _num(f.get("intensity"))
        and _opt_num(f.get("t"))
        for f in fr)


def _ok_heatmap(p: dict) -> bool:
    z = p.get("z")
    if not (isinstance(z, list) and z and all(isinstance(r, list) and r for r in z)):
        return False
    if len({len(r) for r in z}) != 1:
        return False
    return (all(_num(v) for r in z for v in r)
            and isinstance(p.get("x_label"), str)
            and isinstance(p.get("y_label"), str))


def _ok_measurements(p: dict) -> bool:
    items = p.get("items")
    return isinstance(items, list) and all(
        isinstance(i, dict)
        and isinstance(i.get("name"), str)
        and _num(i.get("value"))
        and all(_opt_num(i.get(k)) for k in ("p5", "p95", "percentile"))
        and all(isinstance(i.get(k, ""), str) for k in ("meaning", "why"))
        for i in items)


def _ok_text(p: dict) -> bool:
    paras = p.get("paragraphs")
    return isinstance(paras, list) and all(isinstance(s, str) for s in paras)


CHECKS = {"frames": _ok_frames, "heatmap": _ok_heatmap,
          "measurements": _ok_measurements, "text": _ok_text}


def clean_panels(details: dict) -> None:
    if "panels" not in details:
        return
    panels = details["panels"]
    if not isinstance(panels, list):
        print("[panels] details.panels is not a list; dropped", file=sys.stderr)
        del details["panels"]
        return
    kept = []
    for i, p in enumerate(panels):
        check = CHECKS.get(p.get("type")) if isinstance(p, dict) else None
        if (check is not None and isinstance(p.get("title"), str)
                and isinstance(p.get("caption", ""), str) and check(p)):
            kept.append(p)
        else:
            kind = p.get("type") if isinstance(p, dict) else type(p).__name__
            print(f"[panels] dropped malformed panel #{i} (type={kind!r})", file=sys.stderr)
    details["panels"] = kept
```

- [ ] **Step 4: Call it from the runner**

In `backend/app/runner.py`, add the import at the top with the others:

```python
from .panels import clean_panels
```

and replace the last two lines of `_validate`:

```python
    result.setdefault("details", {})
    return result
```

with:

```python
    result.setdefault("details", {})
    if isinstance(result["details"], dict):
        clean_panels(result["details"])
    return result
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_panels.py tests/test_runner.py -q`
Expected: all PASS.

- [ ] **Step 6: Document panels for plugin authors**

In `docs/MODEL_PACKAGING_GUIDE.md`, at the end of section 3.3 (just before the `---` that precedes section 4), add:

````markdown
### 3.4 Optional evidence panels

`details` may contain a `panels` list. The app shows each panel as its own tab
in the result view. Panels are optional; a plugin without them works exactly as
before. A malformed panel is dropped (the verdict still shows). All numbers must
be finite — never put `NaN` or `Infinity` in a panel.

| `type` | Required fields | Shown as |
|---|---|---|
| `frames` | `frames`: list of `{"t": seconds or null, "image": base64 JPEG, "overlay": base64 RGBA PNG same size as image, "intensity": float}` | frame scrubber with a heat overlay and opacity slider |
| `heatmap` | `z`: rectangular list of lists of floats; `x_label`, `y_label`: str | interactive heatmap with hover values |
| `measurements` | `items`: list of `{"name", "value", "p5", "p95", "percentile", "meaning", "why"}` (`p5`/`p95`/`percentile` may be null) | bars against the 5th–95th percentile band of real data |
| `text` | `paragraphs`: list of str | plain paragraphs |

Every panel also has `"title"` (str) and `"caption"` (str, may be empty). Base64
strings carry no `data:` prefix. Example:

```python
"details": {
    "p_fake": 0.81,
    "panels": [
        {"type": "text", "title": "Why", "caption": "",
         "paragraphs": ["The 2–4 kHz band is unusually flat (97th percentile of real speech)."]}
    ]
}
```
````

In `backend/plugin_template/handler.py`, directly above the line containing `"details": {},` add:

```python
        # Optional: "details" may carry "panels" (frames / heatmap / measurements /
        # text) that the app shows as result tabs. See MODEL_PACKAGING_GUIDE.md §3.4.
```

- [ ] **Step 7: Full backend suite + commit**

Run: `cd backend && .venv/Scripts/python.exe -m pytest -q` → all pass.

```bash
git add backend/app/panels.py backend/app/runner.py backend/tests/test_panels.py docs/MODEL_PACKAGING_GUIDE.md backend/plugin_template/handler.py
git commit -m "feat(backend): optional evidence panels in plugin details, validated by the runner" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Video plugin evidence — Grad-CAM, TSC map, measurements, explanation

**Files:**
- Create: `backend/plugins_src/fsvnet_video/fsv_evidence.py`
- Modify: `backend/plugins_src/fsvnet_video/handler.py`
- Modify: `backend/app/config.py`, `backend/.env.example`, `backend/scripts/install_builtin.py`
- Test: `backend/tests/test_fsv_evidence.py` (new), `backend/tests/test_fsvnet_handler.py` (extend)

**Interfaces:**
- Consumes: panel shapes from Task 1.
- Uses (existing, in `Deepfake-Detection/src`): `fsvnet.tsc_np.tsc_map_np(frames (T,H,W,3) uint8, n_bins=64) -> (map (F,K), spectra (T,K))`, `fsvnet.tsc_np.tsc_descriptors_np(map, spectra) -> dict[str, float]`, `fsvnet.tsc_np.TSC_DESCRIPTOR_NAMES: list[str]`. FSV-Net's spatial branch is `model.spatial.features` (EfficientNet-B0 conv stack, output `(B*T, 1280, 7, 7)` for 224px input); `model(clip, lmf=None)` returns `(logits (B, 2), info)`, class index 1 = fake.
- Produces (in `fsv_evidence.py`):
  - `gradcam(model, clip) -> np.ndarray` shape `(T, H, W)`, values in [0, 1], one scale across the clip.
  - `colorize(cam: np.ndarray) -> np.ndarray` `(H, W, 4)` uint8 RGBA.
  - `frames_panel(crops: np.ndarray (T,H,W,3) uint8, cams: np.ndarray (T,H,W), times: list[float | None]) -> dict`
  - `load_reference(results_dir: str) -> dict[str, np.ndarray] | None`
  - `tsc_panels(crops: np.ndarray (T,S,S,3) uint8, reference: dict | None) -> tuple[list[dict], list[dict], str | None]` → `(panels, measurement_items, note)`; `note` explains an omitted measurements panel.
  - `explanation_panel(decision: str, p_fake: float, use_tsc: bool, items: list[dict]) -> dict`
- Produces (in `handler.py`): `_verdict(p_fake: float) -> tuple[str, float]`; `details` gains `"panels"` and `"evidence_errors": list[str]`. Env var `FSV_EVIDENCE=0` skips all evidence (used by the test that proves the verdict is unaffected).
- Produces (in `app/config.py`): `settings.results_dir: Path`; `plugin_env()` always includes `FSVNET_RESULTS`.

- [ ] **Step 1: Write the failing unit tests for `fsv_evidence`**

Create `backend/tests/test_fsv_evidence.py`:

```python
import base64
import importlib.util
import io
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[2] / "Deepfake-Detection"
SRC = REPO / "src"
PLUGIN = Path(__file__).resolve().parents[1] / "plugins_src" / "fsvnet_video"

pytestmark = pytest.mark.skipif(not SRC.exists(), reason="fsvnet source not available")


@pytest.fixture(scope="module")
def ev():
    sys.path.insert(0, str(SRC))
    spec = importlib.util.spec_from_file_location("fsv_evidence", PLUGIN / "fsv_evidence.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _reference(ev, rng):
    from fsvnet.tsc_np import TSC_DESCRIPTOR_NAMES
    return {n: rng.normal(size=200) for n in TSC_DESCRIPTOR_NAMES}


def test_colorize_shape_and_alpha(ev):
    cam = np.zeros((10, 12)); cam[5, 6] = 1.0
    rgba = ev.colorize(cam)
    assert rgba.shape == (10, 12, 4) and rgba.dtype == np.uint8
    assert rgba[0, 0, 3] == 0 and rgba[5, 6, 3] > 150


def test_gradcam_on_tiny_model(ev):
    import torch
    import torch.nn as nn

    class Tiny(nn.Module):
        def __init__(self):
            super().__init__()
            self.spatial = nn.Module()
            self.spatial.features = nn.Conv2d(3, 4, kernel_size=8, stride=8)
            self.head = nn.Linear(4, 2)

        def forward(self, clip, lmf=None):
            B, T = clip.shape[:2]
            f = self.spatial.features(clip.reshape(B * T, *clip.shape[2:]))
            pooled = f.mean(dim=(2, 3)).reshape(B, T, -1).mean(dim=1)
            return self.head(pooled), {}

    torch.manual_seed(0)
    clip = torch.randn(1, 3, 3, 32, 32)
    cams = ev.gradcam(Tiny().eval(), clip)
    assert cams.shape == (3, 32, 32)
    assert cams.min() >= 0.0 and cams.max() <= 1.0 + 1e-6


def test_frames_panel_encodes_every_frame(ev):
    from PIL import Image
    crops = np.full((2, 16, 16, 3), 128, np.uint8)
    cams = np.random.default_rng(0).random((2, 16, 16))
    p = ev.frames_panel(crops, cams, [0.0, None])
    assert p["type"] == "frames" and len(p["frames"]) == 2
    assert p["frames"][1]["t"] is None
    ov = Image.open(io.BytesIO(base64.b64decode(p["frames"][0]["overlay"])))
    assert ov.mode == "RGBA" and ov.size == (16, 16)
    assert 0.0 <= p["frames"][0]["intensity"] <= 1.0


def test_tsc_panels_with_reference(ev):
    rng = np.random.default_rng(1)
    crops = rng.integers(0, 255, (16, 64, 64, 3), dtype=np.uint8)
    panels, items, note = ev.tsc_panels(crops, _reference(ev, rng))
    assert [p["type"] for p in panels] == ["heatmap", "measurements"]
    assert note is None and len(items) == 10
    z = panels[0]["z"]
    assert len({len(r) for r in z}) == 1
    assert all(0.0 <= i["percentile"] <= 100.0 for i in items)
    assert all(i["p5"] <= i["p95"] for i in items)


def test_tsc_panels_without_reference_keeps_heatmap(ev):
    crops = np.random.default_rng(2).integers(0, 255, (16, 64, 64, 3), dtype=np.uint8)
    panels, items, note = ev.tsc_panels(crops, None)
    assert [p["type"] for p in panels] == ["heatmap"]
    assert items == [] and "reference" in note


def test_tsc_panels_short_clip_omits_measurements(ev):
    # Review Focus 2: fewer than 8 frames cannot be compared with the 8-frame reference
    rng = np.random.default_rng(3)
    crops = rng.integers(0, 255, (5, 64, 64, 3), dtype=np.uint8)
    panels, items, note = ev.tsc_panels(crops, _reference(ev, rng))
    assert [p["type"] for p in panels] == ["heatmap"]
    assert items == [] and "8 frames" in note


def test_explanation_lists_anomalies_most_extreme_first(ev):
    items = [
        {"name": "temporal_whiteness", "value": 0.9, "p5": 0.1, "p95": 0.5, "percentile": 99.0,
         "meaning": "m1", "why": "w1"},
        {"name": "flicker_index", "value": -9.0, "p5": -8.0, "p95": -6.0, "percentile": 2.0,
         "meaning": "m2", "why": ""},
        {"name": "map_energy", "value": 1.0, "p5": 0.5, "p95": 2.0, "percentile": 50.0,
         "meaning": "", "why": ""},
    ]
    p = ev.explanation_panel("FAKE", 0.83, True, items)
    text = " ".join(p["paragraphs"])
    assert p["type"] == "text"
    assert text.index("temporal_whiteness") < text.index("flicker_index")
    assert "map_energy" not in text


def test_explanation_with_no_anomalies_says_not_proof(ev):
    p = ev.explanation_panel("REAL", 0.2, False, [])
    assert any("not proof" in s for s in p["paragraphs"])
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_fsv_evidence.py -q`
Expected: ERROR — `fsv_evidence.py` does not exist.

- [ ] **Step 3: Implement `backend/plugins_src/fsvnet_video/fsv_evidence.py`**

```python
"""Evidence panels for the FSV-Net video plugin.

Grad-CAM over the spatial branch, Surya's temporal-spectral-coherence (TSC) map,
TSC measurements ranked against the training real videos, and an explanation
traced to those measurements. handler.py calls each piece inside try/except:
a failure drops that panel and never touches the verdict."""
from __future__ import annotations

import base64
import csv
import io
import math
from pathlib import Path

import numpy as np

REFERENCE_FILE = "tsc_descriptors_08f.csv"
REFERENCE_FRAMES = 8   # the reference CSV was built from 8 frames per clip

# Plain-English meaning of each TSC measurement (wording from Surya's
# streamlit/app.py MEANING table). (what it measures, why it matters)
MEANING = {
    "temporal_whiteness": ("whether fine detail flickers like sensor noise",
                           "real camera grain is temporally white; generated "
                           "detail is over-smooth"),
    "temporal_peakiness": ("energy concentrated at one flicker rate",
                           "blending and colour correction leave a rate here"),
    "flicker_index": ("too much or too little fine-scale flicker", ""),
    "fine_ring_acf1": ("frame-to-frame correlation of fine detail",
                       "near 1 means over-smooth, i.e. computed rather than "
                       "captured"),
}

# magma-like colour ramp: (position, (r, g, b))
_MAGMA = [(0.00, (0, 0, 4)), (0.25, (81, 18, 124)), (0.50, (183, 55, 121)),
          (0.75, (252, 137, 97)), (1.00, (252, 253, 191))]


def colorize(cam: np.ndarray) -> np.ndarray:
    """cam (H, W) in [0, 1] -> RGBA uint8; transparent where the CAM is zero."""
    c = np.clip(cam, 0.0, 1.0)
    pos = [p for p, _ in _MAGMA]
    rgb = np.stack([np.interp(c, pos, [col[k] for _, col in _MAGMA])
                    for k in range(3)], axis=-1)
    alpha = np.clip(c * 0.85 * 255.0, 0, 255)
    return np.concatenate([rgb, alpha[..., None]], axis=-1).astype(np.uint8)


def gradcam(model, clip) -> np.ndarray:
    """Grad-CAM of the FAKE logit over model.spatial.features, one scale for the clip."""
    import torch
    import torch.nn.functional as F

    store = {}

    def hook(_module, _inp, out):
        if not out.requires_grad:          # a frozen backbone still gets a gradient here
            out = out.detach().requires_grad_(True)
        out.retain_grad()
        store["act"] = out
        return out

    handle = model.spatial.features.register_forward_hook(hook)
    try:
        with torch.enable_grad():
            model.zero_grad(set_to_none=True)
            logits, _ = model(clip, lmf=None)
            logits[0, 1].backward()
    finally:
        handle.remove()

    act = store["act"]
    grad = act.grad
    weights = grad.mean(dim=(2, 3), keepdim=True)
    cam = torch.relu((weights * act).sum(dim=1, keepdim=True))
    cam = F.interpolate(cam, size=tuple(clip.shape[-2:]), mode="bilinear",
                        align_corners=False)[:, 0]
    cam = cam.detach().cpu().numpy().astype(np.float64)
    peak = float(cam.max())
    return cam / peak if peak > 0 else cam


def _b64(img, fmt: str, **kw) -> str:
    buf = io.BytesIO()
    img.save(buf, format=fmt, **kw)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def frames_panel(crops: np.ndarray, cams: np.ndarray, times: list) -> dict:
    from PIL import Image
    frames = []
    for i in range(len(crops)):
        t = times[i] if i < len(times) else None
        frames.append({
            "t": None if t is None else round(float(t), 3),
            "image": _b64(Image.fromarray(crops[i]), "JPEG", quality=85),
            "overlay": _b64(Image.fromarray(colorize(cams[i]), "RGBA"), "PNG"),
            "intensity": round(float(cams[i].mean()), 4),
        })
    return {
        "type": "frames",
        "title": "Where the model looked (Grad-CAM)",
        "caption": ("Brighter regions pushed the spatial branch's FAKE score up the most. "
                    "All frames share one colour scale, so intensities are comparable. "
                    "This shows what drove the score, not proof of where any "
                    "manipulation is."),
        "frames": frames,
    }


def load_reference(results_dir: str):
    """Training-real TSC descriptor distributions, or None if the CSV is missing."""
    from fsvnet.tsc_np import TSC_DESCRIPTOR_NAMES
    path = Path(results_dir) / REFERENCE_FILE if results_dir else None
    if path is None or not path.exists():
        return None
    cols = {n: [] for n in TSC_DESCRIPTOR_NAMES}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("split") != "train" or row.get("label") != "0":
                continue
            for n in TSC_DESCRIPTOR_NAMES:
                try:
                    v = float(row.get(n, ""))
                except ValueError:
                    continue
                if math.isfinite(v):
                    cols[n].append(v)
    return {n: np.asarray(v) for n, v in cols.items() if v}


def tsc_panels(crops: np.ndarray, reference):
    from fsvnet.tsc_np import tsc_descriptors_np, tsc_map_np

    n = len(crops)
    idx = np.unique(np.linspace(0, n - 1, min(REFERENCE_FRAMES, n)).round().astype(int))
    tsc_map, spectra = tsc_map_np(crops[idx], n_bins=64)
    panels = [{
        "type": "heatmap",
        "title": "Temporal spectral coherence",
        "caption": ("How strongly each spatial-frequency ring flickers at each temporal "
                    "frequency across the sampled face frames. A measurement, not the "
                    "model's reasoning."),
        "z": np.round(tsc_map, 4).tolist(),
        "x_label": "radial frequency ring (low to high)",
        "y_label": "temporal frequency (slow to fast)",
    }]

    if len(idx) < REFERENCE_FRAMES:
        return panels, [], (f"Only {len(idx)} distinct face frames were available; the "
                            f"reference was built from {REFERENCE_FRAMES} frames, so "
                            "percentiles would not be comparable and are omitted.")
    if not reference:
        return panels, [], ("TSC reference distribution (tsc_descriptors_08f.csv) not "
                            "found, so measurements cannot be ranked and are omitted.")

    desc = tsc_descriptors_np(tsc_map, spectra)
    items = []
    for name, value in desc.items():
        base = reference.get(name)
        if base is None or not math.isfinite(value):
            continue
        p5, p95 = np.percentile(base, [5, 95])
        what, why = MEANING.get(name, ("", ""))
        items.append({
            "name": name,
            "value": round(float(value), 6),
            "p5": round(float(p5), 6),
            "p95": round(float(p95), 6),
            "percentile": round(float((base < value).mean() * 100.0), 1),
            "meaning": what,
            "why": why,
        })
    panels.append({
        "type": "measurements",
        "title": "Forensic measurements vs real videos",
        "caption": ("Each bar places this clip's value against the 5th–95th percentile "
                    "range of the training real videos. Outside that range is flagged. "
                    "These are measurements, not the model's decision."),
        "items": items,
    })
    return panels, items, None


def explanation_panel(decision: str, p_fake: float, use_tsc: bool, items: list) -> dict:
    branches = ("its spatial, frequency and SRM branches plus temporal coherence (TSC)"
                if use_tsc else "its spatial, frequency and SRM branches")
    paras = [f"FSV-Net called this {decision} with a {p_fake * 100:.0f}% probability of "
             f"face-swap manipulation, using {branches}."]
    anomalies = [i for i in items if i.get("percentile") is not None
                 and (i["percentile"] < 5 or i["percentile"] > 95)]
    anomalies.sort(key=lambda i: -abs(i["percentile"] - 50))
    if anomalies:
        paras.append(f"{len(anomalies)} measured "
                     f"{'quantity is' if len(anomalies) == 1 else 'quantities are'} outside "
                     "the 5th–95th percentile of the real videos the model was trained on:")
        for i in anomalies:
            side = "unusually high" if i["percentile"] > 95 else "unusually low"
            line = f"{i['name']} = {i['value']:.4f}: {i['percentile']:.0f}th percentile, {side}."
            if i.get("meaning"):
                line += f" It measures {i['meaning']}."
            if i.get("why"):
                line += f" {i['why'][0].upper()}{i['why'][1:]}."
            paras.append(line)
    elif items:
        paras.append("No measured quantity fell outside the 5th–95th percentile of real "
                     "training videos. That is not proof of authenticity: it means these "
                     "measurements found nothing unusual, and a manipulation this model has "
                     "never seen would look exactly like this.")
    else:
        paras.append("No ranked measurements were available for this clip, so the verdict "
                     "cannot be traced to measurements here. That is not proof of "
                     "authenticity either way.")
    paras.append("Every line above is a measurement taken from this video and placed against "
                 "the training real videos; nothing is generated prose. The verdict comes "
                 "from the network and the measurements from forensic operators. They can "
                 "disagree, and when they do, that is worth more than either alone.")
    return {"type": "text", "title": "Why: the verdict traced to measurements",
            "caption": "", "paragraphs": paras}
```

- [ ] **Step 4: Run the unit tests to verify they pass**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_fsv_evidence.py -q`
Expected: 8 passed.

- [ ] **Step 5: Add `results_dir` to config**

In `backend/app/config.py`, inside `Settings.__init__`, after the line `self._fsvnet_ckpts = ...` add:

```python
        self.results_dir = (BACKEND_ROOT / os.environ.get(
            "FSVNET_RESULTS", "../Deepfake-Detection/results")).resolve()
```

and in `plugin_env`, before `return env`, add:

```python
        env["FSVNET_RESULTS"] = str(self.results_dir)
```

In `backend/.env.example`, after the `FSVNET_CHECKPOINTS=` line add:

```
FSVNET_RESULTS=../Deepfake-Detection/results
```

- [ ] **Step 6: Wire evidence into the handler**

In `backend/plugins_src/fsvnet_video/handler.py`:

(a) Replace the whole `_read_frames` function with a version that also returns timestamps:

```python
def _read_frames(path, want):
    """Returns (frames (T,H,W,3) RGB uint8, times list[float | None])."""
    import cv2
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise RuntimeError("video could not be decoded (codec/corruption)")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    frames, times = [], []
    idxs = (np.unique(np.linspace(0, total - 1, min(want, total)).astype(int))
            if total > 0 else range(want))
    for i in idxs:
        if total > 0:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, fr = cap.read()
        if not ok:
            continue
        frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
        times.append(round(int(i) / fps, 3) if (total > 0 and fps > 0) else None)
    cap.release()
    if not frames:
        raise RuntimeError("no frames could be decoded")
    return np.stack(frames), times
```

(b) Add this helper below `_read_frames`:

```python
def _verdict(p_fake):
    """(decision, score). UNCERTAIN reports max(p, 1-p): a near coin-flip stays near 0.5."""
    if p_fake < UNCERTAIN_LO:
        return "REAL", 1.0 - p_fake
    if p_fake > UNCERTAIN_HI:
        return "FAKE", p_fake
    return "UNCERTAIN", max(p_fake, 1.0 - p_fake)
```

(c) Add an evidence builder below `_verdict`:

```python
def _evidence(model, clip, small, crops256, times, decision, p_fake, use_tsc):
    """(panels, errors). Each piece is independent; a failure is reported, never raised."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import fsv_evidence as ev

    panels, errors, items = [], [], []
    try:
        cams = ev.gradcam(model, clip)
        panels.append(ev.frames_panel(small, cams, times))
    except Exception as e:
        errors.append(f"Grad-CAM unavailable: {type(e).__name__}: {e}")
    try:
        reference = ev.load_reference(os.environ.get("FSVNET_RESULTS", ""))
        tsc, items, note = ev.tsc_panels(crops256, reference)
        panels.extend(tsc)
        if note:
            errors.append(note)
    except Exception as e:
        errors.append(f"TSC evidence unavailable: {type(e).__name__}: {e}")
    try:
        panels.append(ev.explanation_panel(decision, p_fake, use_tsc, items))
    except Exception as e:
        errors.append(f"Explanation unavailable: {type(e).__name__}: {e}")
    return panels, errors
```

(d) In `predict`, change `frames = _read_frames(file_path, N_FRAMES)` to:

```python
    frames, times = _read_frames(file_path, N_FRAMES)
```

(e) In `predict`, replace the block from `if p_fake < UNCERTAIN_LO:` through the end of the function (the whole verdict mapping, `channels`, `caveat`, `explanation` and the `return {...}`) with:

```python
    decision, score = _verdict(p_fake)

    channels = "spatial + frequency + SRM" + (" + temporal coherence (TSC)" if use_tsc else "")
    caveat = ("" if face_ratio >= 0.6 else
              f" A face was found in only {face_ratio*100:.0f}% of sampled frames, "
              "so treat this as unreliable.")
    verdict_txt = (f"Verdict: {decision}: the probability sits inside the undecided band "
                   f"({UNCERTAIN_LO:.2f}–{UNCERTAIN_HI:.2f}), so no side is claimed."
                   if decision == "UNCERTAIN" else
                   f"Verdict: {decision} (certainty {score:.2f}).")
    explanation = (
        f"FSV-Net analysed {len(cropped.frames)} sampled frames using {channels}. "
        f"Estimated probability of face-swap manipulation: {p_fake:.2f}. "
        f"{verdict_txt}{caveat} "
        "Trained on Celeb-DF-v2 face swaps; treat other manipulation types as untested."
    )
    details = {"p_fake": round(p_fake, 4), "face_ratio": round(face_ratio, 3),
               "use_tsc": use_tsc, "frames": len(cropped.frames),
               "uncertain_band": [UNCERTAIN_LO, UNCERTAIN_HI]}
    if os.environ.get("FSV_EVIDENCE", "1") != "0":
        panels, errors = _evidence(model, clip, small, cropped.frames, times,
                                   decision, p_fake, use_tsc)
        details["panels"] = panels
        details["evidence_errors"] = errors
    return {
        "decision": decision,
        "score": round(float(score), 4),
        "explanation": explanation,
        "details": details,
    }
```

- [ ] **Step 7: Extend the end-to-end handler test**

Replace the body of `backend/tests/test_fsvnet_handler.py` from the line `def test_video_handler_returns_valid_verdict(monkeypatch):` to the end of the file with:

```python
def _load(monkeypatch):
    monkeypatch.setenv("FSVNET_SRC", str(SRC))
    monkeypatch.setenv("FSVNET_RESULTS", str(REPO / "results"))
    import importlib.util
    hp = Path(__file__).resolve().parents[1] / "plugins_src" / "fsvnet_video" / "handler.py"
    spec = importlib.util.spec_from_file_location("fsv_handler", hp)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def test_video_handler_returns_valid_verdict(monkeypatch):
    mod = _load(monkeypatch)
    out = mod.predict(str(CLIP), str(CKPT))
    assert out["decision"] in {"FAKE", "REAL", "UNCERTAIN"}
    assert 0.0 <= out["score"] <= 1.0 and isinstance(out["explanation"], str)


def test_video_handler_evidence_panels(monkeypatch):
    import json
    from app.panels import clean_panels
    mod = _load(monkeypatch)
    out = mod.predict(str(CLIP), str(CKPT))
    d = out["details"]
    types = [p["type"] for p in d["panels"]]
    assert types == ["frames", "heatmap", "measurements", "text"], d["evidence_errors"]
    frames = d["panels"][0]["frames"]
    assert len(frames) == d["frames"]
    assert all(f["t"] is None or f["t"] >= 0 for f in frames)
    items = d["panels"][2]["items"]
    assert items and all(0.0 <= i["percentile"] <= 100.0 for i in items)
    before = len(d["panels"])
    clean_panels(d)                       # the runner must keep every panel we produce
    assert len(d["panels"]) == before
    json.dumps(out, allow_nan=False)


def test_evidence_does_not_change_the_verdict(monkeypatch):
    mod = _load(monkeypatch)
    with_ev = mod.predict(str(CLIP), str(CKPT))
    monkeypatch.setenv("FSV_EVIDENCE", "0")
    without = mod.predict(str(CLIP), str(CKPT))
    assert "panels" not in without["details"]
    assert with_ev["details"]["p_fake"] == without["details"]["p_fake"]
    assert with_ev["decision"] == without["decision"]


def test_uncertain_score_is_not_inflated(monkeypatch):
    mod = _load(monkeypatch)
    assert mod._verdict(0.5) == ("UNCERTAIN", 0.5)
    d, s = mod._verdict(0.53)
    assert d == "UNCERTAIN" and abs(s - 0.53) < 1e-9
    assert mod._verdict(0.2)[0] == "REAL" and mod._verdict(0.9)[0] == "FAKE"
```

- [ ] **Step 8: Run the handler tests**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_fsvnet_handler.py tests/test_fsv_evidence.py -q`
Expected: all pass (the handler tests take ~1–2 minutes on CPU; they are skipped only if the checkpoint or demo clip is missing).

- [ ] **Step 9: Let the install script replace the installed video plugin**

In `backend/scripts/install_builtin.py`, change the signature and the install line of `build_and_install`:

```python
def build_and_install(src_name: str, checkpoint: str, replace_id: str | None = None):
```

replace

```python
    entry = Registry(get_store(), settings.plugins_root / "plugins").install_zip(zpath)
```

with

```python
    reg = Registry(get_store(), settings.plugins_root / "plugins")
    entry = reg.update_zip(replace_id, zpath) if replace_id else reg.install_zip(zpath)
```

and replace the `__main__` block with:

```python
if __name__ == "__main__":
    # --replace MODEL_ID swaps the files of an already-installed model in place
    replace = sys.argv[sys.argv.index("--replace") + 1] if "--replace" in sys.argv else None
    build_and_install("fsvnet_video", "fsvnet_dfe_C1.pt", replace_id=replace)
```

Then reinstall the running plugin:

Run: `cd backend && .venv/Scripts/python.exe scripts/install_builtin.py --replace fsv-net-face-swap-video`
Expected: `installed fsv-net-face-swap-video (video)`

- [ ] **Step 10: Full suite + commit**

Run: `cd backend && .venv/Scripts/python.exe -m pytest -q` → all pass.

```bash
git add backend/plugins_src/fsvnet_video backend/app/config.py backend/.env.example backend/scripts/install_builtin.py backend/tests/test_fsv_evidence.py backend/tests/test_fsvnet_handler.py
git commit -m "feat(backend): video evidence panels: Grad-CAM, TSC map, ranked measurements, traced explanation" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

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

### Task 4: `/api/research` and `/api/settings` (watermark)

**Files:**
- Create: `backend/app/research.py`, `backend/app/app_settings.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_research_settings.py`

**Interfaces:**
- Consumes: `settings.results_dir` (Task 2), `settings.plugins_root`, `require_admin` (existing in `main.py`).
- Produces:
  - `GET /api/research` → `{"comparison": [row…], "ablations": [row…], "calibration": [row…], "leakage": [row…], "integrity": [row…], "figures": ["name.png", …]}`. Rows are dicts keyed by the CSV header; numeric cells are floats, empty cells `null`, other cells strings.
  - `GET /api/research/figures/{name}` → the PNG, or 404.
  - `GET /api/settings` → `{"watermark_text": str}`.
  - `PUT /api/settings` (header `X-Admin-Password`) body `{"watermark_text": str}` → `{"watermark_text": str}` (trimmed). 401 bad password; 422 if longer than 80 characters, not a string, or not Latin-1 encodable.
  - Python: `load_research(results_dir: Path) -> dict`, `figure_path(results_dir: Path, name: str) -> Path | None`, `load_settings(path: Path) -> dict`, `save_settings(path: Path, watermark_text: str) -> dict`, `DEFAULT_WATERMARK`, `MAX_WATERMARK = 80`.

- [ ] **Step 1: Write the failing tests**

Create `backend/tests/test_research_settings.py`:

```python
import importlib

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def results(tmp_path):
    r = tmp_path / "results"
    (r / "comparison").mkdir(parents=True)
    (r / "visualizations").mkdir()
    (r / "comparison.csv").write_text(
        "Model,ROC-AUC,Latency (ms)\nB0,0.74,\nC3,0.63,57.9\n", encoding="utf-8")
    (r / "ablations.csv").write_text(
        "comparison,delta AUC,verdict\nC3 - B0,-0.1111,RESOLVED\n", encoding="utf-8")
    (r / "comparison" / "leakage_cost.csv").write_text(
        "Split regime,linear AUC\nleaky,0.61\n", encoding="utf-8")
    (r / "visualizations" / "roc.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
    (r / "visualizations" / "notes.txt").write_text("x", encoding="utf-8")
    return r


@pytest.fixture
def client(tmp_path, results):
    import app.config as config
    config.settings.plugins_root = tmp_path / "models"
    config.settings.results_dir = results
    config.settings.admin_password = "secret"
    config.settings.supabase_url = ""
    config.settings.supabase_key = ""
    import app.main as main
    importlib.reload(main)
    return TestClient(main.app)


def test_research_reads_csvs_and_figures(client):
    body = client.get("/api/research").json()
    assert body["comparison"] == [{"Model": "B0", "ROC-AUC": 0.74, "Latency (ms)": None},
                                  {"Model": "C3", "ROC-AUC": 0.63, "Latency (ms)": 57.9}]
    assert body["ablations"][0]["verdict"] == "RESOLVED"
    assert body["calibration"] == []                 # file missing -> empty list
    assert body["leakage"][0]["linear AUC"] == 0.61
    assert body["integrity"] == []
    assert body["figures"] == ["roc.png"]


def test_research_missing_dir_is_all_empty(client, tmp_path):
    import app.config as config
    config.settings.results_dir = tmp_path / "nope"
    body = client.get("/api/research").json()
    assert all(v == [] for v in body.values())


def test_figure_served_and_traversal_refused(client):
    r = client.get("/api/research/figures/roc.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    assert client.get("/api/research/figures/notes.txt").status_code == 404
    assert client.get("/api/research/figures/..%2Fcomparison.csv").status_code == 404
    assert client.get("/api/research/figures/missing.png").status_code == 404


def test_settings_default_then_update_persists(client):
    from app.app_settings import DEFAULT_WATERMARK
    assert client.get("/api/settings").json() == {"watermark_text": DEFAULT_WATERMARK}
    r = client.put("/api/settings", json={"watermark_text": "  CONFIDENTIAL  "},
                   headers={"X-Admin-Password": "secret"})
    assert r.status_code == 200 and r.json() == {"watermark_text": "CONFIDENTIAL"}
    import app.main as main
    importlib.reload(main)                            # fresh app instance reads the file
    assert TestClient(main.app).get("/api/settings").json() == {"watermark_text": "CONFIDENTIAL"}


def test_settings_empty_text_allowed(client):
    r = client.put("/api/settings", json={"watermark_text": ""},
                   headers={"X-Admin-Password": "secret"})
    assert r.status_code == 200 and r.json() == {"watermark_text": ""}


def test_settings_requires_password(client):
    assert client.put("/api/settings", json={"watermark_text": "x"}).status_code == 401
    assert client.put("/api/settings", json={"watermark_text": "x"},
                      headers={"X-Admin-Password": "wrong"}).status_code == 401


@pytest.mark.parametrize("value", ["x" * 81, 123, "Deepfake 🔍", "ಪರಿಶೀಲನೆ"])
def test_settings_rejects_bad_text(client, value):
    # Review Focus 3: text the PDF fonts cannot draw is refused, not saved
    r = client.put("/api/settings", json={"watermark_text": value},
                   headers={"X-Admin-Password": "secret"})
    assert r.status_code == 422
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_research_settings.py -q`
Expected: FAIL (404s / `ModuleNotFoundError: app.app_settings`).

- [ ] **Step 3: Implement `backend/app/research.py`**

```python
"""Read-only access to Surya's result tables and figures for the models page."""
from __future__ import annotations

import csv
import math
from pathlib import Path

FILES = {
    "comparison": "comparison.csv",
    "ablations": "ablations.csv",
    "calibration": "calibration.csv",
    "leakage": "comparison/leakage_cost.csv",
    "integrity": "comparison/evaluation_integrity.csv",
}


def _cell(v):
    if v is None or v.strip() == "":
        return None
    try:
        f = float(v)
    except ValueError:
        return v
    return f if math.isfinite(f) else None


def _figures_dir(results_dir: Path) -> Path:
    return Path(results_dir) / "visualizations"


def load_research(results_dir: Path) -> dict:
    out = {}
    for key, rel in FILES.items():
        p = Path(results_dir) / rel
        if not p.is_file():
            out[key] = []
            continue
        with p.open(encoding="utf-8", newline="") as f:
            out[key] = [{k: _cell(v) for k, v in row.items()} for row in csv.DictReader(f)]
    fig = _figures_dir(results_dir)
    out["figures"] = sorted(p.name for p in fig.glob("*.png")) if fig.is_dir() else []
    return out


def figure_path(results_dir: Path, name: str) -> Path | None:
    """Only a bare *.png name that is actually listed in the folder is served."""
    fig = _figures_dir(results_dir)
    if Path(name).name != name or not name.endswith(".png") or not fig.is_dir():
        return None
    allowed = {p.name for p in fig.glob("*.png")}
    return fig / name if name in allowed else None
```

- [ ] **Step 4: Implement `backend/app/app_settings.py`**

```python
"""App-wide settings editable from the admin panel (currently: the PDF watermark)."""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT_WATERMARK = "PESU C-ISFCR · Media Authenticity Verification"
MAX_WATERMARK = 80


def load_settings(path: Path) -> dict:
    data = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
    wm = data.get("watermark_text") if isinstance(data, dict) else None
    return {"watermark_text": wm if isinstance(wm, str) else DEFAULT_WATERMARK}


def save_settings(path: Path, watermark_text: str) -> dict:
    s = {"watermark_text": watermark_text.strip()}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)                     # atomic: never a half-written settings file
    return s
```

- [ ] **Step 5: Add the routes to `backend/app/main.py`**

Change the imports at the top: replace

```python
from fastapi.responses import JSONResponse
from pydantic import BaseModel
```

with

```python
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator
```

and add after `from .analyze import analyze_file`:

```python
from .app_settings import MAX_WATERMARK, load_settings, save_settings
from .research import figure_path, load_research
```

Append to the end of the file:

```python
@app.get("/api/research")
def research():
    return load_research(settings.results_dir)


@app.get("/api/research/figures/{name}")
def research_figure(name: str):
    p = figure_path(settings.results_dir, name)
    if p is None:
        raise HTTPException(status_code=404, detail="no such figure")
    return FileResponse(p, media_type="image/png")


def _settings_path():
    return settings.plugins_root / "settings.json"


class SettingsBody(BaseModel):
    watermark_text: str = Field(max_length=MAX_WATERMARK)

    @field_validator("watermark_text")
    @classmethod
    def pdf_drawable(cls, v: str) -> str:
        try:
            v.encode("latin-1")
        except UnicodeEncodeError:
            raise ValueError("use Latin characters only: the PDF's built-in fonts "
                             "cannot draw emoji or non-Latin scripts")
        return v


@app.get("/api/settings")
def get_settings():
    return load_settings(_settings_path())


@app.put("/api/settings")
def put_settings(body: SettingsBody, x_admin_password: str | None = Header(default=None)):
    require_admin(x_admin_password)
    return save_settings(_settings_path(), body.watermark_text)
```

Note: FastAPI validates the body before the handler runs, so a bad body without a password returns 422 rather than 401. That is acceptable (no data is written either way); the tests send the password when checking 422.

- [ ] **Step 6: Run the tests**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_research_settings.py -q` → all pass.
Run: `cd backend && .venv/Scripts/python.exe -m pytest -q` → all pass.

- [ ] **Step 7: Commit**

```bash
git add backend/app/research.py backend/app/app_settings.py backend/app/main.py backend/tests/test_research_settings.py
git commit -m "feat(backend): research data + figures endpoints and admin-editable watermark setting" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: Frontend foundation — design system, logos, header, footer, page transitions

**Files:**
- Create: `frontend/public/brand/pesu-university.png`, `frontend/public/brand/pesu-isfcr.png`, `frontend/public/brand/hex-mesh.png`
- Create: `frontend/lib/content.ts`, `frontend/app/providers.tsx`, `frontend/app/template.tsx`
- Create: `frontend/components/site/Header.tsx`, `Footer.tsx`, `ThemeToggle.tsx`, `PageHeader.tsx`, `Reveal.tsx`
- Create (temporary stubs, replaced by later tasks): `frontend/app/analyze/page.tsx`, `frontend/app/models/page.tsx`, `frontend/app/how-it-works/page.tsx`, `frontend/app/about/page.tsx`
- Modify: `frontend/app/globals.css` (rewrite), `frontend/app/layout.tsx` (rewrite), `frontend/app/page.tsx`, `frontend/app/admin/page.tsx` (wrap in container only), `frontend/package.json` (via npm)
- Delete: `frontend/components/Header.tsx`, `frontend/components/Footer.tsx`

**Interfaces:**
- Produces CSS utility classes used by every later task: `container-page`, `card`, `btn-primary`, `btn-secondary`, `btn-ghost`, `chip`, `num` (monospace tabular numbers), `focus-ring`.
- Produces Tailwind colours: `navy-950/900/800/700`, `brand-orange`, `brand-orange-dark`, `brand-teal`, `verdict-real`, `verdict-fake`, `verdict-uncertain`, and theme-aware `surface`, `surface-muted`, `ink`, `ink-muted`, `line` (these flip in dark mode). Dark mode = `dark` class on `<html>`, variant `dark:`.
- Produces `lib/content.ts` exports: `NAV: {href: string; label: string}[]`, `BRAND`, `SITE`, `CREDITS`.
- Produces components: `<PageHeader eyebrow? title subtitle? />` (navy page-title band), `<Reveal delay?>` (fade-up on scroll into view).

- [ ] **Step 1: Fetch and prepare the logos**

Run from the repo root (PowerShell):

```powershell
New-Item -ItemType Directory -Force frontend/public/brand | Out-Null
$base = "https://static.wixstatic.com/media"
Invoke-WebRequest "$base/40ece4_95ac95b00af4455ea83af2b218622907~mv2.png" -OutFile frontend/public/brand/pesu-university.png
Invoke-WebRequest "$base/cbade5_fc3bd42c72d044e18091ea0778c94001~mv2.png" -OutFile frontend/public/brand/pesu-isfcr.png
Invoke-WebRequest "$base/cbade5_ca5363da380c42f6bb5f0881a82f4623~mv2.png" -OutFile frontend/public/brand/hex-mesh.png
backend/.venv/Scripts/python.exe -c "from PIL import Image; d='frontend/public/brand/'; im=Image.open(d+'pesu-isfcr.png').convert('RGBA'); im.crop(im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()).save(d+'pesu-isfcr.png', optimize=True); im=Image.open(d+'pesu-university.png').convert('RGBA'); im.resize((800, round(800*im.height/im.width)), Image.LANCZOS).save(d+'pesu-university.png', optimize=True); im=Image.open(d+'hex-mesh.png').convert('RGBA'); im.resize((1600, round(1600*im.height/im.width)), Image.LANCZOS).save(d+'hex-mesh.png', optimize=True); [print(f, Image.open(d+f).size) for f in ('pesu-university.png','pesu-isfcr.png','hex-mesh.png')]"
```

Expected output: `pesu-university.png (800, 364)`, `pesu-isfcr.png (290, 442)`, `hex-mesh.png (1600, 854)`. These are the official logos published on isfcr.pes.edu (transparent PNGs).

- [ ] **Step 2: Add the animation library**

Run: `cd frontend && npm install motion@13.5.1 --save-exact`
Expected: `package.json` dependencies gain `"motion": "13.5.1"`. Import it as `import { motion } from "motion/react";`.

- [ ] **Step 3: Rewrite `frontend/app/globals.css`**

```css
@import "tailwindcss";

@custom-variant dark (&:where(.dark, .dark *));

@theme {
  --color-navy-950: #0a1640;
  --color-navy-900: #0e1f58;
  --color-navy-800: #112444;
  --color-navy-700: #1b3270;
  --color-brand-orange: #ea7f26;
  --color-brand-orange-dark: #c9651a;
  --color-brand-teal: #2d80a6;
  --color-verdict-real: #2b7a78;
  --color-verdict-fake: #e21f25;
  --color-verdict-uncertain: #d97706;

  --animate-scan: scan 6s linear infinite;
  --animate-float: float 7s ease-in-out infinite;
  --animate-pulse-ring: pulse-ring 2.4s ease-out infinite;

  @keyframes scan {
    0% { transform: translateY(-120%); }
    100% { transform: translateY(900%); }
  }
  @keyframes float {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-10px); }
  }
  @keyframes pulse-ring {
    0% { transform: scale(0.9); opacity: 0.7; }
    100% { transform: scale(1.35); opacity: 0; }
  }
}

:root {
  --surface: #ffffff;
  --surface-muted: #f4f6fb;
  --ink: #0f172a;
  --ink-muted: #51607a;
  --line: #e3e8f1;
}
.dark {
  --surface: #0f1a33;
  --surface-muted: #0a1226;
  --ink: #e6ebf5;
  --ink-muted: #9aa8c3;
  --line: #22314f;
}

@theme inline {
  --color-surface: var(--surface);
  --color-surface-muted: var(--surface-muted);
  --color-ink: var(--ink);
  --color-ink-muted: var(--ink-muted);
  --color-line: var(--line);
  --font-sans: var(--font-nunito), ui-sans-serif, system-ui, sans-serif;
  --font-mono: var(--font-jetbrains), ui-monospace, monospace;
}

html { scroll-behavior: smooth; }
body {
  background: var(--surface-muted);
  color: var(--ink);
  -webkit-font-smoothing: antialiased;
}

@layer components {
  .container-page {
    width: 100%;
    max-width: 72rem;
    margin-inline: auto;
    padding-inline: 1rem;
  }
  @media (min-width: 640px) {
    .container-page { padding-inline: 1.5rem; }
  }
  .card {
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: 1rem;
    box-shadow: 0 1px 2px rgb(15 31 88 / 0.04), 0 8px 24px -12px rgb(15 31 88 / 0.12);
  }
  .btn-primary, .btn-secondary, .btn-ghost {
    display: inline-flex; align-items: center; justify-content: center; gap: 0.5rem;
    border-radius: 0.75rem; padding: 0.625rem 1.125rem;
    font-weight: 700; font-size: 0.875rem;
    transition: background-color .2s, color .2s, box-shadow .2s, transform .2s;
  }
  .btn-primary { background: var(--color-brand-orange); color: #fff; }
  .btn-primary:hover { background: var(--color-brand-orange-dark); transform: translateY(-1px); }
  .btn-secondary { background: var(--color-navy-900); color: #fff; }
  .btn-secondary:hover { background: var(--color-navy-700); transform: translateY(-1px); }
  .btn-ghost { border: 1px solid var(--line); color: var(--ink); background: transparent; }
  .btn-ghost:hover { background: var(--surface-muted); }
  .btn-primary:disabled, .btn-secondary:disabled, .btn-ghost:disabled {
    opacity: .5; cursor: not-allowed; transform: none;
  }
  .chip {
    display: inline-flex; align-items: center; gap: .375rem;
    border-radius: 999px; padding: .2rem .65rem;
    font-size: .75rem; font-weight: 700; letter-spacing: .02em;
  }
  .num { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
  .focus-ring:focus-visible { outline: 2px solid var(--color-brand-orange); outline-offset: 2px; }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.001ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.001ms !important;
    scroll-behavior: auto !important;
  }
}
```

- [ ] **Step 4: Create `frontend/lib/content.ts`**

```ts
export const NAV = [
  { href: "/", label: "Home" },
  { href: "/analyze", label: "Analyze" },
  { href: "/models", label: "Models" },
  { href: "/how-it-works", label: "How it works" },
  { href: "/about", label: "About" },
];

export const BRAND = {
  pes: { src: "/brand/pesu-university.png", alt: "PES University", width: 800, height: 364 },
  isfcr: { src: "/brand/pesu-isfcr.png", alt: "PESU C-ISFCR", width: 290, height: 442 },
  mesh: "/brand/hex-mesh.png",
};

export const SITE = {
  name: "Media Authenticity Verification",
  org: "PESU Center for Information Security, Forensics and Cyber Resilience (C-ISFCR)",
  address: "11th Floor, BE Block, PES University, 100 Feet Ring Road, Banashankari, Bengaluru 560085",
};

export const CREDITS = [
  { role: "Video model: FSV-Net/DFE", name: "Surya Satvik" },
  { role: "Image model: FreqNet MLP", name: "Taha" },
  { role: "Audio model: AASIST v4", name: "Sneha" },
  { role: "Web application", name: "Taha" },
];
```

- [ ] **Step 5: Create `frontend/app/providers.tsx`**

```tsx
"use client";
import { MotionConfig } from "motion/react";

export default function Providers({ children }: { children: React.ReactNode }) {
  // "user": every motion animation is skipped when the OS asks for reduced motion
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}
```

- [ ] **Step 6: Create `frontend/components/site/ThemeToggle.tsx`**

```tsx
"use client";
import { useSyncExternalStore } from "react";

function subscribe(cb: () => void) {
  const obs = new MutationObserver(cb);
  obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  return () => obs.disconnect();
}
const isDark = () => document.documentElement.classList.contains("dark");

export default function ThemeToggle() {
  const dark = useSyncExternalStore(subscribe, isDark, () => false);
  function toggle() {
    const next = !dark;
    document.documentElement.classList.toggle("dark", next);
    try {
      localStorage.setItem("theme", next ? "dark" : "light");
    } catch {
      /* storage blocked: the toggle still works for this visit */
    }
  }
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
      className="focus-ring grid h-9 w-9 place-items-center rounded-full border border-line text-ink-muted transition hover:text-ink"
    >
      {dark ? (
        <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
        </svg>
      ) : (
        <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
        </svg>
      )}
    </button>
  );
}
```

- [ ] **Step 7: Create `frontend/components/site/Header.tsx`**

```tsx
"use client";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { BRAND, NAV } from "@/lib/content";
import ThemeToggle from "./ThemeToggle";

export default function Header() {
  const path = usePathname();
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const isActive = (href: string) => (href === "/" ? path === "/" : path.startsWith(href));

  return (
    <header
      className={`sticky top-0 z-50 transition-[background-color,box-shadow,border-color] duration-300 ${
        scrolled
          ? "border-b border-line bg-surface/80 shadow-sm backdrop-blur-md"
          : "border-b border-transparent bg-surface"
      }`}
    >
      <div className="container-page flex h-16 items-center gap-3 md:h-20">
        {/* Both logos share one height so neither dominates */}
        <Link href="/" className="focus-ring flex shrink-0 items-center" aria-label="Home">
          <Image
            src={BRAND.pes.src} alt={BRAND.pes.alt}
            width={BRAND.pes.width} height={BRAND.pes.height}
            priority className="h-9 w-auto md:h-12"
          />
        </Link>

        <nav aria-label="Main" className="mx-auto hidden items-center gap-1 md:flex">
          {NAV.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              aria-current={isActive(item.href) ? "page" : undefined}
              className={`focus-ring relative rounded-md px-3 py-2 text-sm font-bold transition-colors ${
                isActive(item.href) ? "text-navy-900 dark:text-white" : "text-ink-muted hover:text-ink"
              }`}
            >
              {item.label}
              {isActive(item.href) && (
                <motion.span
                  layoutId="nav-underline"
                  className="absolute inset-x-3 -bottom-0.5 h-0.5 rounded-full bg-brand-orange"
                  transition={{ type: "spring", stiffness: 500, damping: 40 }}
                />
              )}
            </Link>
          ))}
        </nav>

        <div className="ml-auto flex items-center gap-3 md:ml-0">
          <ThemeToggle />
          <Image
            src={BRAND.isfcr.src} alt={BRAND.isfcr.alt}
            width={BRAND.isfcr.width} height={BRAND.isfcr.height}
            priority className="h-9 w-auto md:h-12"
          />
          <button
            type="button"
            onClick={() => setOpen((o) => !o)}
            aria-expanded={open}
            aria-controls="mobile-nav"
            aria-label="Menu"
            className="focus-ring grid h-9 w-9 place-items-center rounded-md border border-line md:hidden"
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              {open ? <path d="M6 6l12 12M18 6L6 18" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
            </svg>
          </button>
        </div>
      </div>

      <AnimatePresence>
        {open && (
          <motion.nav
            id="mobile-nav"
            aria-label="Mobile"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden border-t border-line bg-surface md:hidden"
          >
            <ul className="container-page flex flex-col py-2">
              {NAV.map((item) => (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    onClick={() => setOpen(false)}
                    aria-current={isActive(item.href) ? "page" : undefined}
                    className={`block rounded-md px-3 py-3 font-bold ${
                      isActive(item.href) ? "bg-surface-muted text-brand-orange" : "text-ink"
                    }`}
                  >
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </motion.nav>
        )}
      </AnimatePresence>
    </header>
  );
}
```

- [ ] **Step 8: Create `frontend/components/site/Footer.tsx`**

```tsx
import Image from "next/image";
import Link from "next/link";
import { BRAND, NAV, SITE } from "@/lib/content";

export default function Footer() {
  return (
    <footer className="mt-auto bg-navy-900 text-slate-300">
      <div className="container-page grid gap-10 py-12 md:grid-cols-3">
        <div className="space-y-4">
          <div className="flex items-center gap-3">
            {/* logos sit on white plates: the PES wordmark is navy and would vanish on navy */}
            <span className="rounded-lg bg-white px-3 py-2">
              <Image src={BRAND.pes.src} alt={BRAND.pes.alt} width={BRAND.pes.width} height={BRAND.pes.height} className="h-9 w-auto" />
            </span>
            <span className="rounded-lg bg-white px-3 py-2">
              <Image src={BRAND.isfcr.src} alt={BRAND.isfcr.alt} width={BRAND.isfcr.width} height={BRAND.isfcr.height} className="h-9 w-auto" />
            </span>
          </div>
          <p className="text-sm leading-relaxed">{SITE.org}</p>
        </div>
        <div>
          <h2 className="mb-3 text-sm font-extrabold uppercase tracking-wider text-white">Explore</h2>
          <ul className="grid grid-cols-2 gap-2 text-sm">
            {NAV.map((n) => (
              <li key={n.href}>
                <Link href={n.href} className="focus-ring hover:text-brand-orange">{n.label}</Link>
              </li>
            ))}
            <li>
              <Link href="/admin" className="focus-ring hover:text-brand-orange">Admin</Link>
            </li>
          </ul>
        </div>
        <div>
          <h2 className="mb-3 text-sm font-extrabold uppercase tracking-wider text-white">Visit</h2>
          <p className="text-sm leading-relaxed">{SITE.address}</p>
        </div>
      </div>
      <div className="border-t border-white/10">
        <p className="container-page py-4 text-xs text-slate-400">
          © {new Date().getFullYear()} PESU C-ISFCR. All rights reserved. Uploaded files are analysed locally and never stored.
        </p>
      </div>
    </footer>
  );
}
```

- [ ] **Step 9: Create `frontend/components/site/PageHeader.tsx` and `Reveal.tsx`**

`PageHeader.tsx`:

```tsx
import { BRAND } from "@/lib/content";

export default function PageHeader({
  eyebrow, title, subtitle,
}: { eyebrow?: string; title: string; subtitle?: string }) {
  return (
    <section className="relative overflow-hidden bg-navy-900 text-white">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-cover bg-bottom opacity-20"
        style={{ backgroundImage: `url(${BRAND.mesh})` }}
      />
      <div className="container-page relative py-12 md:py-16">
        {eyebrow && (
          <p className="mb-2 text-xs font-extrabold uppercase tracking-[0.2em] text-brand-orange">{eyebrow}</p>
        )}
        <h1 className="text-3xl font-extrabold tracking-tight md:text-4xl">{title}</h1>
        {subtitle && <p className="mt-3 max-w-2xl text-slate-300">{subtitle}</p>}
      </div>
    </section>
  );
}
```

`Reveal.tsx`:

```tsx
"use client";
import { motion } from "motion/react";

export default function Reveal({
  children, delay = 0, className,
}: { children: React.ReactNode; delay?: number; className?: string }) {
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-60px" }}
      transition={{ duration: 0.5, delay, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}
```

- [ ] **Step 10: Rewrite `frontend/app/layout.tsx` and add `frontend/app/template.tsx`**

`layout.tsx`:

```tsx
import type { Metadata } from "next";
import { JetBrains_Mono, Nunito_Sans } from "next/font/google";
import "./globals.css";
import Providers from "./providers";
import Header from "@/components/site/Header";
import Footer from "@/components/site/Footer";

const nunito = Nunito_Sans({ subsets: ["latin"], variable: "--font-nunito", display: "swap" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-jetbrains", display: "swap" });

export const metadata: Metadata = {
  title: "Media Authenticity Verification · PESU C-ISFCR",
  description: "Upload an image, video or audio file and get a deepfake verdict with forensic evidence.",
};

// Runs before paint so a saved dark theme never flashes light first.
const THEME_INIT =
  "try{if(localStorage.getItem('theme')==='dark')document.documentElement.classList.add('dark')}catch(e){}";

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning className={`${nunito.variable} ${mono.variable}`}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT }} />
      </head>
      <body className="flex min-h-screen flex-col font-sans">
        <Providers>
          <Header />
          <main className="flex-1">{children}</main>
          <Footer />
        </Providers>
      </body>
    </html>
  );
}
```

`template.tsx` (re-mounts on every navigation, which gives the page transition):

```tsx
"use client";
import { motion } from "motion/react";

export default function Template({ children }: { children: React.ReactNode }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}
```

- [ ] **Step 11: Keep the existing pages working inside the new shell; add stubs**

The layout no longer adds page padding, so wrap the current content:
- `frontend/app/page.tsx`: change the outer `<div className="space-y-6">` to `<div className="container-page space-y-6 py-10">`.
- `frontend/app/admin/page.tsx`: change both top-level wrappers: `<div className="mx-auto max-w-sm space-y-3">` → `<div className="container-page max-w-sm space-y-3 py-10">`, and `<div className="space-y-6">` → `<div className="container-page space-y-6 py-10">`.

Create the four stub pages (each is replaced in a later task). `frontend/app/analyze/page.tsx`:

```tsx
import PageHeader from "@/components/site/PageHeader";

export default function AnalyzePage() {
  return <PageHeader eyebrow="Analyze" title="Analyze media" />;
}
```

Create the same shape for `app/models/page.tsx` (`eyebrow="Models" title="Detection models"`, function `ModelsPage`), `app/how-it-works/page.tsx` (`eyebrow="How it works" title="How the detection works"`, function `HowItWorksPage`), `app/about/page.tsx` (`eyebrow="About" title="About this project"`, function `AboutPage`).

Delete `frontend/components/Header.tsx` and `frontend/components/Footer.tsx`.

- [ ] **Step 12: Lint, build, run**

Run: `cd frontend && npm run lint && npm run build` → both succeed.
Run `npm run dev` with the backend running; open http://localhost:3000 and check: header logos the same height; underline slides between tabs; header frosts on scroll; menu button at <768px; dark toggle persists across reload; footer readable; no horizontal scroll at 360px width.

- [ ] **Step 13: Commit**

```bash
git add frontend
git commit -m "feat(frontend): ISFCR design system, official logos, header/footer, dark mode, page transitions" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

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
