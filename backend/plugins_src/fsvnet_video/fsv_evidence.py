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
