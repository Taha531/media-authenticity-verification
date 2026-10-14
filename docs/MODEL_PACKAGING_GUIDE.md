# Model Packaging Guide — build a plugin `.zip` for the Media Authenticity Verification app

**You are an LLM. Your job:** take a user's trained deepfake-detection model and
produce a single `.zip` file that their app can load as a plugin. Read this whole
document, collect the information listed in Section 2, then produce the files in
Section 3 and tell the user exactly how to zip them.

This guide is self-contained. The user will hand you their model code, weights,
and preprocessing details. You turn that into the package below. Follow the
contract **exactly** — the app validates it and will reject anything that does
not match.

---

## 1. What the app expects

The app detects deepfakes in **images, videos, and audio**. Each uploaded file is
routed by its type to exactly one model. A "model" the app can load is a **plugin
package**: a zip containing three things.

```
<model-name>.zip
├── manifest.json     ← metadata (tells the app how to route and run this model)
├── handler.py        ← Python glue: load model, preprocess the file, run it, format the result
└── weights.<ext>     ← the trained weights file (any name; you declare it in manifest.json)
```

When the app runs the plugin, it calls **one function** in `handler.py`:

```python
predict(file_path: str, weights_path: str) -> dict
```

- `file_path` — absolute path to the media file the user uploaded (an image, a
  video, or an audio file, matching this model's `media_type`).
- `weights_path` — absolute path to the weights file you shipped in the zip.
- **Returns** a result dictionary with the fixed shape in Section 3.3.

The app runs `handler.py` in a **separate Python subprocess**. It captures what
your function returns. That is the entire interface. Everything model-specific —
architecture, preprocessing, thresholds — lives inside `handler.py`.

---

## 2. Information you MUST collect before writing anything

Ask the user for each item you don't already have. Do not guess — a wrong
preprocessing step produces confident garbage.

1. **Media type** — does this model take an **image**, a **video**, or an
   **audio** file? (Exactly one.)
2. **Framework** — PyTorch, TensorFlow/Keras, ONNX, scikit-learn, other?
3. **Model architecture** — the code or class that builds the network. If it's a
   named architecture (e.g. ResNet18, RawNet2, EfficientNet-B0), get the exact
   variant. You need enough to **instantiate the empty model**, then load weights.
4. **Weights file** — filename and format (`.pt`, `.pth`, `.onnx`, `.h5`,
   `.pkl`, …). How were they saved — a full `state_dict`, a pickled model, a
   checkpoint dict with a nested key?
5. **Preprocessing** — the EXACT steps the model was trained with:
   - images: resize dimensions, color order (RGB/BGR), normalization
     mean/std, face-cropping (yes/no + how), value range (0–1 or 0–255).
   - video: how many frames, how sampled (uniform? first N?), per-frame
     preprocessing (same as images), face-cropping, frame stacking/order.
   - audio: sample rate, mono/stereo, duration/trimming, feature
     (waveform? mel-spectrogram? MFCC?) and its parameters (n_fft, hop, n_mels…).
6. **Output interpretation** — what does the raw model output mean? Which index
   or sign is "fake"? Is it a logit, a probability, two-class softmax? What
   threshold separates fake from real? Is there an "uncertain" band?
7. **Extra dependencies** — any library beyond `numpy`/`torch` the handler needs
   (e.g. `librosa`, `torchaudio`, `opencv-python`, `timm`, `onnxruntime`).

If the user cannot answer 5 or 6, stop and tell them you need it — the plugin is
meaningless without correct preprocessing and output interpretation.

---

## 3. Produce these files

### 3.1 `manifest.json`

```json
{
  "name": "Human-readable model name",
  "version": "1.0",
  "media_type": "image",
  "accepts": [".jpg", ".jpeg", ".png", ".webp"],
  "entrypoint": "handler.py:predict",
  "weights": "weights.pt",
  "requirements": ["timm==1.0.9"]
}
```

Field rules:

| Field | Required | Rule |
|---|---|---|
| `name` | yes | Short descriptive label shown in the admin panel. |
| `version` | yes | Any string. |
| `media_type` | yes | Exactly one of `"image"`, `"video"`, `"audio"`. **This is the routing key.** |
| `accepts` | yes | List of lowercase file extensions (with the dot) this model handles. Must be consistent with `media_type`. |
| `entrypoint` | yes | Always `"handler.py:predict"` unless the user wants a different filename/function. |
| `weights` | yes | The exact weights filename as it appears in the zip. |
| `requirements` | optional | List of pip requirement strings for libraries beyond the app's base (`numpy`, `torch`). Omit or use `[]` if none. The admin installs these into the backend environment before using the plugin. |

Typical `accepts` by type:
- image: `[".jpg", ".jpeg", ".png", ".webp", ".bmp"]`
- video: `[".mp4", ".mov", ".avi", ".mkv", ".webm"]`
- audio: `[".wav", ".mp3", ".flac", ".m4a", ".ogg"]`

### 3.2 `handler.py` — the contract

```python
"""Plugin handler. The app calls predict() in a subprocess."""

# Imports at module top. Only import what the model needs.
# Non-stdlib deps (torch, numpy, librosa, …) must be declared in
# manifest.json "requirements" so the admin can install them.


def predict(file_path: str, weights_path: str) -> dict:
    """
    file_path    : absolute path to the uploaded media file.
    weights_path : absolute path to the weights file shipped in this package.

    Returns the result dict defined in Section 3.3.
    Raise an exception on any failure — DO NOT return a fake verdict.
    """
    ...
```

**Hard rules for `handler.py`:**

1. **Load weights from `weights_path`.** Never hardcode a path. The app decides
   where the package lives.
2. **Do all preprocessing inside `predict`** (or helpers it calls). The file at
   `file_path` is raw and untouched.
3. **Never print to stdout.** The app reads your result as JSON from stdout via
   its runner, so any stray `print()` corrupts it. Log to `stderr` if you must
   (`import sys; print(..., file=sys.stderr)`).
4. **No network calls, no downloads.** Everything needed is in the package or in
   the declared `requirements`. A model that tries to download weights at runtime
   will fail on an offline demo machine.
5. **On failure, raise.** A missing file, a decode error, a shape mismatch — let
   it raise. The app catches it and reports "model failed" honestly. Returning a
   guessed `REAL`/`FAKE` is the one thing you must never do.
6. **Be deterministic.** Set eval mode, disable gradients, seed if any sampling
   is involved. The same file should give the same verdict.

### 3.3 Return dictionary — fixed shape

```python
{
    "decision": "FAKE",          # one of: "FAKE", "REAL", "UNCERTAIN"
    "score": 0.87,               # float 0.0–1.0: certainty of the decision (see below)
    "explanation": "Mel-spectrogram energy in 2–4 kHz is abnormally flat, "
                   "consistent with vocoder synthesis. Model confidence 0.87.",
    "details": {                 # optional; any JSON-serializable extras
        "raw_logit": 1.9,
        "threshold": 0.5
    }
}
```

Semantics:
- **`decision`** — the verdict. Map the model's probability to a verdict using
  the user's threshold. Use `"UNCERTAIN"` when the probability sits in a
  user-defined middle band (e.g. 0.45–0.55) instead of forcing a side.
- **`score`** — how certain the model is **in its decision**, 0–1. Common choice:
  if `p_fake` is the probability of "fake", then `score = p_fake` when decision is
  FAKE and `score = 1 - p_fake` when decision is REAL. For UNCERTAIN use
  `score = max(p_fake, 1 - p_fake)`, so a near coin-flip reads near 0.5 and never
  as high certainty. Make it monotonic and honest; do not inflate.
- **`explanation`** — one short paragraph of plain text for a non-expert. Ground
  it in what the model actually measured. No markdown, no fabricated specifics.
- **`details`** — optional diagnostics (raw outputs, thresholds, per-frame
  scores). Must be JSON-serializable (no numpy types — cast with `float()`/
  `int()`/`.tolist()`).

All values must be JSON-serializable. Cast numpy/torch scalars to Python types.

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
| `text` | `paragraphs`: list of str; optional `headings` (one str per paragraph), `register` (`"technical"` or `"plain"`), `evidence_ids` | paragraphs with optional sub-headings |
| `bars` | `items`: list of `{"label", "value", "detail"}`; optional `signed` (bool), `value_label` | signed bars around zero (red = towards FAKE, blue = towards REAL) |
| `timeline` | `points`: list of `{"x", "y", "label"}`; `x_label`, `y_label`; optional `signed`, `y_range`, `bands` (`[{"from","to","label"}]`), `highlight` (indices) | bar chart (signed) or line with shaded bands |
| `regions` | `image`: base64 JPEG; `regions`: list of `{"label", "box": [x0,y0,x1,y1] in 0-1, "value", "detail", "outside"}`; optional `overlay`, `scale` (`"ratio"` or `"signed"`), `value_label` | the image with coloured boxes and a ranked list |

Every panel also has `"title"` (str) and `"caption"` (str, may be empty), and may
set `"tab"` (str: which result tab it appears in; panels sharing a tab are stacked)
and `"featured"` (bool: also shown, compact, in the Overview "Why this verdict"
card). `frames` may add a per-frame `"score"` and panel-level `"colormap"`
(`"magma"` or `"diverging"`), `"legend"` and `"intensity_label"`; `heatmap` may add
`"colormap"`, `"x_ticks"`, `"y_ticks"`, `"x_name"`, `"y_name"`, `"value_name"`.

`details.key_findings` (optional list of short strings) feeds the numbered list in
the Overview card. For the two explanation tabs, build both registers from one fact
list with `plugin_template/narrate.py` (copy it into your plugin) so the technical
and plain-English text can never disagree. A `calibration.json` next to the
weights (see `plugin_template/calib.py`) switches a plugin from fixed thresholds to
a calibrated probability and a validation-fitted abstention band. Base64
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

---

## 4. Worked example — a PyTorch image classifier

This is a complete, valid plugin. Adapt it; do not ship it unchanged.

**manifest.json**
```json
{
  "name": "EfficientNet-B0 image deepfake detector",
  "version": "1.0",
  "media_type": "image",
  "accepts": [".jpg", ".jpeg", ".png", ".webp"],
  "entrypoint": "handler.py:predict",
  "weights": "weights.pt",
  "requirements": ["timm==1.0.9", "pillow"]
}
```

**handler.py**
```python
import sys
import numpy as np
import torch
import timm
from PIL import Image

# --- preprocessing the model was trained with (from the user) ---
IMG_SIZE = 224
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
UNCERTAIN_LO, UNCERTAIN_HI = 0.45, 0.55


def _build_model(weights_path: str) -> torch.nn.Module:
    model = timm.create_model("efficientnet_b0", pretrained=False, num_classes=2)
    blob = torch.load(weights_path, map_location="cpu")
    state = blob.get("state_dict", blob) if isinstance(blob, dict) else blob
    model.load_state_dict(state, strict=True)
    model.eval()
    return model


def _preprocess(file_path: str) -> torch.Tensor:
    img = Image.open(file_path).convert("RGB").resize((IMG_SIZE, IMG_SIZE))
    arr = np.asarray(img, dtype=np.float32) / 255.0      # 0..1, RGB
    arr = (arr - MEAN) / STD
    chw = np.transpose(arr, (2, 0, 1))                   # HWC -> CHW
    return torch.from_numpy(chw).unsqueeze(0)            # add batch dim


def predict(file_path: str, weights_path: str) -> dict:
    model = _build_model(weights_path)
    x = _preprocess(file_path)
    with torch.no_grad():
        logits = model(x)
        p_fake = float(torch.softmax(logits, dim=1)[0, 1])  # index 1 == "fake"

    if p_fake < UNCERTAIN_LO:
        decision, score = "REAL", 1.0 - p_fake
    elif p_fake > UNCERTAIN_HI:
        decision, score = "FAKE", p_fake
    else:
        decision, score = "UNCERTAIN", 1.0 - abs(p_fake - 0.5) * 2

    explanation = (
        f"The spatial deepfake classifier assigned a manipulation probability of "
        f"{p_fake:.2f}. Verdict: {decision} (certainty {score:.2f})."
    )
    return {
        "decision": decision,
        "score": round(score, 4),
        "explanation": explanation,
        "details": {"p_fake": round(p_fake, 4),
                    "uncertain_band": [UNCERTAIN_LO, UNCERTAIN_HI]},
    }
```

For **video**, add frame sampling (e.g. decode N evenly-spaced frames with
`opencv-python`, preprocess each like an image, run the model per frame or as a
clip, then aggregate — mean probability is a safe default) and declare
`opencv-python` in `requirements`.

For **audio**, load the waveform (e.g. `librosa.load(file_path, sr=16000,
mono=True)`), build the feature the model expects (waveform or mel-spectrogram),
run the model, map to a verdict. Declare `librosa`/`torchaudio` in
`requirements`.

---

## 5. Self-check before you deliver

Verify every item. If any fails, fix it before producing the zip.

- [ ] `manifest.json` is valid JSON and has all required fields.
- [ ] `media_type` is exactly `image`, `video`, or `audio`, and `accepts`
      matches that type.
- [ ] `weights` in the manifest equals the actual weights filename in the zip.
- [ ] `handler.py` defines `predict(file_path, weights_path)` with that exact
      signature.
- [ ] `predict` loads weights from `weights_path` (no hardcoded paths), does all
      preprocessing, and sets the model to eval / no-grad.
- [ ] It returns the exact dict shape: `decision` ∈ {FAKE, REAL, UNCERTAIN},
      `score` a float 0–1, `explanation` a plain string, `details` JSON-safe.
- [ ] No `print()` to stdout anywhere in the handler path. No network/download.
- [ ] All returned numbers are Python types (`float`/`int`), not numpy/torch.
- [ ] Every non-stdlib import is listed in `requirements` (except `numpy`/`torch`,
      which the app already has).
- [ ] Failures raise exceptions; nothing returns a fabricated verdict.

---

## 6. How to zip it (tell the user)

Put the three files **at the top level of the zip** — not inside an extra folder.
The app expects `manifest.json` at the zip root.

Correct structure inside the zip:
```
manifest.json
handler.py
weights.pt
```

Commands:

```bash
# from inside the folder that contains the three files:
zip my-model.zip manifest.json handler.py weights.pt
```

```powershell
# PowerShell (Windows): select the three files, not the folder
Compress-Archive -Path manifest.json, handler.py, weights.pt -DestinationPath my-model.zip
```

Common mistake to avoid: zipping the *parent folder* so the zip contains
`my-model/manifest.json`. The manifest must be at the root.

Deliver the finished `my-model.zip` to the app admin, who uploads it in the admin
panel. The app validates the manifest, registers the model, and from then on
routes every matching upload to it automatically.
