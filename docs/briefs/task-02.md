# Copilot brief 2 of 12: Video plugin evidence — Grad-CAM, TSC map, measurements, explanation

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

When done, reply with: the files you changed, the test/lint/build output (last lines), and the commit hash.
