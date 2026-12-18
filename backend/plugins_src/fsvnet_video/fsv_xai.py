"""Faithful explanations for the FSV-Net video plugin.

Every number here is a *measured* counterfactual on the deployed model, not a
gradient heuristic:

* calibration      Platt scaling fitted on the identity-disjoint Celeb-DF-v2 val
                   split, re-priored to a 50/50 deployment prior. The abstention
                   band is the val-fitted selective-prediction band, mapped into
                   the same space, so decisions are exactly the fitted ones.
* frame influence  freeze-mode temporal occlusion: frame k is replaced by its
                   neighbour and the change in the fake margin is read off.
                   (On 32 test clips this ranking removed ~10x more margin than a
                   random ranking; attention weights did not beat random.)
* branch Shapley   exact Shapley values over the fusion branches (2^K coalitions
                   on cached branch embeddings; efficiency holds to ~1e-7).
* face regions     blur one approximate face region in every frame, re-score.

handler.py calls each piece inside try/except; a failure drops that panel and
never touches the verdict.
"""
from __future__ import annotations

import base64
import io
import itertools
import json
import math
import os
from typing import Dict, List, Optional, Sequence

import numpy as np

# ---------------------------------------------------------------------------
# calibration
# ---------------------------------------------------------------------------

CALIBRATION_FILE = "calibration.json"


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x)) if x >= 0 else math.exp(x) / (1.0 + math.exp(x))


def _logit(p: float, eps: float = 1e-7) -> float:
    p = min(max(p, eps), 1 - eps)
    return math.log(p / (1 - p))


def load_calibration(plugin_dir: str) -> Optional[dict]:
    """calibration.json next to the weights, or None (handler then keeps its
    fixed band). Written by scripts/finetune_video.py / fit_video_calibration.py."""
    path = os.path.join(plugin_dir, CALIBRATION_FILE)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        cal = json.load(f)
    for k in ("a", "b", "fit_prior", "band"):
        if k not in cal:
            raise ValueError(f"{CALIBRATION_FILE} is missing '{k}'")
    return cal


def calibrated(margin: float, cal: dict) -> dict:
    """fake margin z -> calibrated P(fake) under the deployment prior, plus the
    abstention band in the same space.

    Platt gives p = sigmoid(a z + b) under the val prior pi_v. Re-priorising to
    pi_d subtracts log-odds(pi_v) - log-odds(pi_d) from the logit. The band was
    fitted on val-prior probabilities, so it is shifted by the same amount:
    every decision is identical to the val-fitted one; only the displayed
    probability stops assuming that 3 in 4 uploads are fakes."""
    pi_v = float(cal["fit_prior"])
    pi_d = float(cal.get("deploy_prior", 0.5))
    shift = _logit(pi_v) - _logit(pi_d)
    s = float(cal["a"]) * margin + float(cal["b"]) - shift
    lo, hi = (float(x) for x in cal["band"])
    return {
        "p": _sigmoid(s),
        "band": [_sigmoid(_logit(lo) - shift), _sigmoid(_logit(hi) - shift)],
        "deploy_prior": pi_d,
    }


# ---------------------------------------------------------------------------
# model plumbing: per-frame embeddings computed once, reused by every
# temporal counterfactual
# ---------------------------------------------------------------------------

def _margin(logits) -> np.ndarray:
    a = logits.detach().float().cpu().numpy()
    return a[:, 1] - a[:, 0]


class FrameCache:
    """Per-frame branch embeddings for one clip (B=1).

    Spatial / frequency / SRM embeddings are per-frame, so a temporal
    counterfactual that only rearranges frames can reuse them; only the
    temporal encoders, the clip-level TSC branch and the head are re-run."""

    def __init__(self, model, clip):
        import torch
        self.model, self.clip = model, clip
        B, T = clip.shape[:2]
        assert B == 1, "FrameCache expects a single clip"
        self.T = T
        flat = clip.reshape(B * T, *clip.shape[2:])
        with torch.no_grad():
            spectra = None
            if model.use["tsc"]:
                _, ev = model.tsc(clip, return_evidence=True)
                spectra = ev["spectra"].reshape(B * T, model.n_bins)
            self.e = {}
            if model.use["spatial"]:
                self.e["spatial"] = model.spatial(flat).reshape(B, T, -1)
            if model.use["frequency"]:
                self.e["frequency"] = model.frequency(flat, spectra).reshape(B, T, -1)
            if model.use["srm"]:
                e, _ = model.srm(flat, return_residual_energy=True)
                self.e["srm"] = e.reshape(B, T, -1)

    def margins(self, orders: Sequence[Sequence[int]]) -> np.ndarray:
        """Fake margin for each frame order (a list of T frame indices)."""
        import torch
        m = self.model
        idx = torch.as_tensor(np.asarray(orders), dtype=torch.long)       # (N, T)
        n = idx.shape[0]
        enc = {"spatial": "temp_spatial", "frequency": "temp_freq", "srm": "temp_srm"}
        with torch.no_grad():
            embs = []
            for name in m.branch_names:
                if name in enc:
                    seq = self.e[name][0][idx]                            # (N, T, D)
                    pooled, _ = getattr(m, enc[name])(seq, None)
                    embs.append(pooled)
                elif name == "tsc":
                    out = []
                    for k in range(0, n, 4):                              # bound memory
                        clip_k = self.clip[0][idx[k:k + 4]]               # (n', T, C, H, W)
                        e, _ = m.tsc(clip_k, return_evidence=False)
                        out.append(e)
                    embs.append(torch.cat(out, 0))
                else:                                                     # lmf: never on uploads
                    embs.append(torch.zeros(n, m.branch_dim))
            fused, _ = m.fusion(*embs)
            return _margin(m.classifier(fused))


def frame_influence(model, clip) -> dict:
    """Freeze-mode temporal occlusion. Frame k is replaced by frame k-1 (frame 0
    by frame 1); influence_k = margin(full) - margin(without k). Positive means
    the frame pushed the clip towards FAKE."""
    cache = FrameCache(model, clip)
    T = cache.T
    base = list(range(T))
    orders = [base]
    for k in range(T):
        o = base.copy()
        o[k] = k - 1 if k > 0 else min(1, T - 1)
        orders.append(o)
    m = cache.margins(orders)
    return {"full": float(m[0]), "influence": (m[0] - m[1:]).astype(float).tolist()}


# ---------------------------------------------------------------------------
# exact branch Shapley
# ---------------------------------------------------------------------------

def branch_shapley(model, clip) -> dict:
    """Exact Shapley values of each fusion branch for the fake margin.

    v(S) = margin with every branch outside S zeroed (the same ablation as
    model.forward(ablate_branches=...)), evaluated on embeddings cached from
    one forward pass. phi sums to v(all) - v(empty) exactly."""
    import torch
    with torch.no_grad():
        _, info = model(clip, lmf=None, return_evidence=True)
        names = list(info["branch_names"])
        embs = [info["embeddings"][n] for n in names]
        K = len(names)
        coalitions = list(itertools.product([0, 1], repeat=K))
        # evaluate all 2^K coalitions in one batch
        stacked = [torch.cat([embs[j] * coalitions[i][j] for i in range(len(coalitions))], 0)
                   for j in range(K)]
        fused, _ = model.fusion(*stacked)
        v = _margin(model.classifier(fused))
    value = {c: float(x) for c, x in zip(coalitions, v)}
    phi = []
    for j in range(K):
        s = 0.0
        for c in coalitions:
            if c[j]:
                continue
            size = sum(c)
            w = math.factorial(size) * math.factorial(K - size - 1) / math.factorial(K)
            with_j = tuple(1 if i == j else c[i] for i in range(K))
            s += w * (value[with_j] - value[c])
        phi.append(s)
    full, empty = value[tuple([1] * K)], value[tuple([0] * K)]
    return {"names": names, "phi": phi, "full": full, "empty": empty,
            "residual": full - empty - sum(phi)}


# ---------------------------------------------------------------------------
# face-region occlusion
# ---------------------------------------------------------------------------

# Boxes (x0, y0, x1, y1) as fractions of the square face crop. crop_clip pads the
# detector's face box by 30% (face spans ~0.115-0.885 of the crop), and these
# are canonical positions inside a frontal face box. They are approximate: the
# regions panel draws them on the frame so a viewer can see where they fell.
REGIONS = [
    ("Forehead", (0.25, 0.15, 0.75, 0.31)),
    ("Eyes & brows", (0.17, 0.31, 0.83, 0.47)),
    ("Left cheek", (0.14, 0.47, 0.38, 0.65)),
    ("Nose", (0.38, 0.47, 0.62, 0.65)),
    ("Right cheek", (0.62, 0.47, 0.86, 0.65)),
    ("Mouth & chin", (0.28, 0.65, 0.72, 0.88)),
]
BACKGROUND = "Hair, ears & background"


def _blur_box(frames: np.ndarray, box, invert: bool = False) -> np.ndarray:
    import cv2
    out = frames.copy()
    H, W = frames.shape[1:3]
    x0, y0, x1, y1 = (int(round(v * s)) for v, s in zip(box, (W, H, W, H)))
    for t in range(len(frames)):
        blurred = cv2.GaussianBlur(frames[t], (0, 0), sigmaX=6)
        if invert:                                   # blur everything outside the box
            keep = frames[t][y0:y1, x0:x1].copy()
            out[t] = blurred
            out[t][y0:y1, x0:x1] = keep
        else:
            out[t][y0:y1, x0:x1] = blurred[y0:y1, x0:x1]
    return out


FACE_BOX = (0.115, 0.115, 0.885, 0.885)


def _area(box) -> float:
    return max(0.0, box[2] - box[0]) * max(0.0, box[3] - box[1])


def region_occlusion(model, small: np.ndarray, normalise, base_margin: float,
                     cams: Optional[np.ndarray] = None, on_step=None) -> dict:
    """small: (T, 224, 224, 3) uint8 crops.

    Blurring *any* area removes fine detail, and fine detail is most of what a
    face-swap detector reads, so raw blur deltas mostly track area and the
    generic "less detail" effect. Each region is therefore scored relative to
    the other face regions:

        delta_r   = margin(original) - margin(region r blurred)
        effect_r  = delta_r / area_r                 (per unit of image area)
        density_r = effect_r / mean(effect over the six face regions)

    density > 1: the region carries more evidence per pixel than the average
    face region; < 1: less. The common "blur removes detail" effect cancels in
    the ratio. Raw deltas are kept for the audit trail."""
    import torch
    variants, rows = [], []
    for label, box in REGIONS:
        variants.append(_blur_box(small, box))
        rows.append({"label": label, "box": list(box)})
    variants.append(_blur_box(small, FACE_BOX, invert=True))
    rows.append({"label": BACKGROUND, "box": list(FACE_BOX), "outside": True})

    margins = []
    with torch.no_grad():
        for k in range(0, len(variants), 2):
            clips = torch.cat([normalise(v)[None] for v in variants[k:k + 2]], 0)
            logits, _ = model(clips, lmf=None)
            margins.extend(_margin(logits).tolist())
            if on_step:
                on_step(len(margins), len(variants))

    face_area = _area(FACE_BOX)
    for r, m in zip(rows, margins):
        r["delta"] = float(base_margin - m)
        r["area"] = (1.0 - face_area) if r.get("outside") else _area(r["box"])
        r["effect"] = r["delta"] / r["area"]
    face = [r["effect"] for r in rows if not r.get("outside")]
    mean_eff = float(np.mean(face))
    agree = np.mean([np.sign(e) == np.sign(mean_eff) for e in face])
    usable = abs(mean_eff) > 1e-3 and agree >= 2 / 3
    if usable:
        for r in rows:
            r["density"] = r["effect"] / mean_eff

    total = float(cams.sum()) if cams is not None else 0.0
    H, W = small.shape[1:3]
    if cams is not None and total > 0:
        for r in rows:
            x0, y0, x1, y1 = (int(round(v * s)) for v, s in zip(r["box"], (W, H, W, H)))
            inside = float(cams[:, y0:y1, x0:x1].sum())
            r["cam_share"] = (total - inside) / total if r.get("outside") else inside / total
    return {"rows": rows, "mean_effect": mean_eff, "usable": usable}


# ---------------------------------------------------------------------------
# panels
# ---------------------------------------------------------------------------

BRANCH_LABEL = {
    "spatial": "Appearance (EfficientNet-B0)",
    "frequency": "Frequency fingerprint (2-D FFT)",
    "srm": "Sensor-noise residual (SRM)",
    "tsc": "Temporal flicker of fine detail (TSC)",
    "lmf": "Landmark motion (LMF)",
}
BRANCH_PLAIN = {
    "spatial": "how the face looks",
    "frequency": "the pattern of fine detail across the picture",
    "srm": "the camera's noise 'fingerprint'",
    "tsc": "how fine texture flickers from frame to frame",
    "lmf": "how facial features move together",
}


def _b64(img, fmt: str, **kw) -> str:
    buf = io.BytesIO()
    img.save(buf, format=fmt, **kw)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def timeline_panel(influence: List[float], times: list) -> dict:
    pts = []
    for k, v in enumerate(influence):
        t = times[k] if k < len(times) else None
        pts.append({"x": float(t) if t is not None else float(k),
                    "y": round(float(v), 4), "label": f"frame {k + 1}"})
    return {
        "type": "timeline", "tab": "Timeline",
        "title": "Which moments drove the verdict",
        "caption": ("Each bar is a measured counterfactual: the frame was replaced by its "
                    "neighbour and the clip re-scored. Bars above zero pushed the score "
                    "towards FAKE, below zero towards REAL. Units are the model's "
                    "fake-vs-real evidence (log-odds)."),
        "x_label": "time in clip (s)" if any(t is not None for t in times) else "frame",
        "y_label": "push towards FAKE",
        "signed": True,
        "points": pts,
    }


def shapley_panel(sh: dict) -> dict:
    total = sum(abs(p) for p in sh["phi"]) or 1.0
    items = []
    for n, p in sorted(zip(sh["names"], sh["phi"]), key=lambda x: -abs(x[1])):
        share = abs(p) / total * 100
        items.append({
            "label": BRANCH_LABEL.get(n, n),
            "value": round(float(p), 4),
            "detail": (f"{share:.0f}% of the total evidence; looks at "
                       f"{BRANCH_PLAIN.get(n, n)}. Pushes towards "
                       f"{'FAKE' if p > 0 else 'REAL'}."),
        })
    return {
        "type": "bars", "tab": "Signals", "featured": True,
        "title": "Which forensic signals decided it",
        "caption": (f"Exact Shapley values over the model's {len(items)} fusion branches "
                    f"({2 ** len(items)} coalitions, each branch switched off by zeroing "
                    "its embedding). They add up exactly to the clip's score relative to "
                    "an all-branches-off baseline "
                    f"({sh['full'] - sh['empty']:+.2f}). Positive = towards FAKE."),
        "value_label": "evidence (log-odds)",
        "signed": True,
        "items": items,
    }


def regions_panel(crop: np.ndarray, overlay_png: Optional[str], occ: dict,
                  frame_label: str, decision: str) -> dict:
    from PIL import Image
    rows, usable = occ["rows"], occ["usable"]
    items = []
    for r in rows:
        if usable:
            val = r["density"]
            txt = (f"{val:.1f}x the evidence per pixel of an average face region "
                   f"(blurring it moved the FAKE evidence by {-r['delta']:+.2f}).")
        else:
            val = r["delta"]
            txt = f"Blurring it moved the FAKE evidence by {-r['delta']:+.2f}."
        if "cam_share" in r:
            txt += f" {r['cam_share'] * 100:.0f}% of the Grad-CAM heat falls here."
        items.append({"label": r["label"], "box": [round(v, 3) for v in r["box"]],
                      "value": round(float(val), 4), "outside": bool(r.get("outside")),
                      "detail": txt})
    direction = "FAKE" if occ["mean_effect"] > 0 else "REAL"
    if usable:
        how = ("Each box was blurred in every frame and the clip re-scored. Because blurring "
               "anything removes fine detail, each box is compared per pixel with the "
               "average face region: hotter boxes hold more of the evidence (which here "
               f"points towards {direction}) than an average region of the same size; "
               "1.0x is average.")
    else:
        how = ("The face regions disagreed about the direction of the evidence, so "
               "per-region shares would be noise. Raw changes are shown instead.")
    panel = {
        "type": "regions", "tab": "Face regions", "featured": True,
        "title": "Which parts of the face carried the evidence",
        "caption": (how + " Boxes are approximate positions for a centred face crop, drawn "
                    f"so you can see where they fell. Shown on {frame_label}."),
        "image": _b64(Image.fromarray(crop), "JPEG", quality=88),
        "scale": "ratio" if usable else "signed",
        "value_label": ("evidence per pixel vs average face region" if usable
                        else "change in FAKE evidence"),
        "regions": items,
    }
    if overlay_png:
        panel["overlay"] = overlay_png
    return panel


def summary_points(decision: str, cal_p: float, sh: Optional[dict],
                   regions: Optional[dict], influence: Optional[List[float]],
                   times: list) -> List[str]:
    """Short, number-backed bullets for the Overview 'why' card. Every sentence is
    built from a measurement above; nothing is generated."""
    pts = []
    if sh:
        k = int(np.argmax(np.abs(sh["phi"])))
        p = sh["phi"][k]
        total = sum(abs(x) for x in sh["phi"]) or 1.0
        pts.append(f"Strongest signal: {BRANCH_PLAIN.get(sh['names'][k], sh['names'][k])} "
                   f"({abs(p) / total * 100:.0f}% of the evidence, towards "
                   f"{'FAKE' if p > 0 else 'REAL'}).")
    if regions and regions.get("usable"):
        face = [r for r in regions["rows"] if not r.get("outside") and "density" in r]
        if face:
            r = max(face, key=lambda r: r["density"])
            pts.append(f"Evidence is most concentrated around the {r['label'].lower()} "
                       f"({r['density']:.1f}x the average face region).")
    if influence:
        k = int(np.argmax(np.abs(influence)))
        t = times[k] if k < len(times) else None
        when = f"at {t:.1f} s" if t is not None else f"frame {k + 1}"
        pts.append(f"Most decisive moment: {when} "
                   f"({'towards FAKE' if influence[k] > 0 else 'towards REAL'}, "
                   f"{influence[k]:+.2f}).")
    return pts


# ---------------------------------------------------------------------------
# two-register explanation (technical / plain English) from one fact list
# ---------------------------------------------------------------------------

TSC_PLAIN = {
    "flicker_index": "the balance between fast flicker in the finest detail and slow, broad change",
    "temporal_whiteness": "whether the finest detail flickers randomly over time, as real camera noise does",
    "temporal_whiteness_coarse": "whether broader detail changes randomly over time, as real footage does",
    "temporal_peakiness": "whether flicker is concentrated at one steady rate, which editing tools can leave behind",
    "temporal_hf_ratio": "how much of the change over time is quick flicker rather than slow change",
    "radial_hf_ratio": "how much of the picture's energy sits in fine detail rather than broad shapes",
    "fine_ring_acf1": "how similar the fine detail stays from one frame to the next",
    "coarse_ring_acf1": "how similar the broad structure stays from one frame to the next",
    "spectral_drift": "how much the overall texture drifts during the clip",
    "map_energy": "the overall amount of frame-to-frame texture change",
}


def narration_facts(decision: str, p: float, p_raw: float, margin: float, band,
                    cal: Optional[dict], face_ratio: float, n_frames: int,
                    sh: Optional[dict], occ: Optional[dict],
                    influence: Optional[List[float]], times: list,
                    tsc_items: List[dict]) -> List[dict]:
    import narrate as N
    facts = []
    calibrated = cal is not None
    lo, hi = band
    # 1. verdict
    tech = (f"Decision {decision}: P(fake) = {p:.3f} "
            + (f"(Platt-calibrated, a={cal['a']}, b={cal['b']}, fitted on "
               f"{cal.get('fit_split', 'val')}; re-priored from {cal['fit_prior']:.3f} to "
               f"{cal.get('deploy_prior', 0.5):.2f}); raw softmax {p_raw:.3f}, fake margin "
               f"{margin:+.3f}. " if calibrated else f"(uncalibrated softmax); fake margin {margin:+.3f}. ")
            + f"Abstention band [{lo:.3f}, {hi:.3f}]"
            + (f": on the identity-disjoint test split this band kept "
               f"{cal['test_coverage'] * 100:.1f}% of clips at {cal['test_selective_accuracy'] * 100:.1f}% "
               f"selective accuracy." if calibrated and "test_coverage" in cal else "."))
    if decision == "UNCERTAIN":
        plain = N.abstain_plain("video")
    else:
        plain = (f"Our best reading: this video is {N.chance_phrase(p, band, calibrated, 'face-swapped')}. "
                 f"The model's estimate is {N.pct(p)}.")
    facts.append({"id": "verdict", "tech": tech, "plain": plain, "heading": "The short answer"})
    # 2. input quality
    if face_ratio < 0.6:
        facts.append({"id": "faces",
                      "tech": f"Face detected in {face_ratio * 100:.0f}% of probed frames "
                              f"(< 60%): crops fall back to the frame centre; treat the score as unreliable.",
                      "plain": f"A face was found in only {face_ratio * 100:.0f}% of the frames we checked, "
                               "so the model was often looking at the wrong part of the picture. "
                               "Don't rely on this result.",
                      "heading": "A warning first"})
    # 3. branches
    if sh:
        total = sum(abs(x) for x in sh["phi"]) or 1.0
        parts = ", ".join(f"{n} {v:+.3f}" for n, v in zip(sh["names"], sh["phi"]))
        k = int(np.argmax(np.abs(sh["phi"])))
        n, v = sh["names"][k], sh["phi"][k]
        facts.append({
            "id": "branches",
            "tech": (f"Exact branch Shapley (2^{len(sh['names'])} coalitions, ablation by zeroing the "
                     f"pooled embedding), in fake-margin units: {parts}; sum "
                     f"{sum(sh['phi']):+.3f} = v(all) {sh['full']:+.3f} - v(none) {sh['empty']:+.3f}. "
                     f"Dominant branch: {n} ({abs(v) / total * 100:.0f}% of |phi|)."),
            "plain": (f"The model checks the face in {len(sh['names'])} different ways. The one that "
                      f"mattered most here was {BRANCH_PLAIN.get(n, n)}: it made up about "
                      f"{abs(v) / total * 100:.0f}% of the evidence and pointed towards "
                      f"{'a fake' if v > 0 else 'a real video'}."),
            "heading": "What the decision rested on"})
    # 4. regions
    if occ and occ.get("usable"):
        face = sorted([r for r in occ["rows"] if not r.get("outside")],
                      key=lambda r: -r["density"])
        top = face[0]
        bg = next((r for r in occ["rows"] if r.get("outside")), None)
        dens = ", ".join(f"{r['label']} {r['density']:.2f}x" for r in face)
        facts.append({
            "id": "regions",
            "tech": (f"Region occlusion (Gaussian blur sigma=6 in all {n_frames} frames, "
                     f"per-pixel effect normalised by the mean of the six face regions): {dens}"
                     + (f"; outside-face {bg['density']:.2f}x" if bg else "") + "."),
            "plain": (f"When we blurred different parts of the face and asked the model again, the "
                      f"{top['label'].lower()} area mattered most: about {top['density']:.1f} times "
                      "as much as an average part of the face of the same size."
                      + (" The background mattered less than the face." if bg and bg['density'] < 1
                         else " The background mattered at least as much as the face, which is "
                              "worth noting: the model may be reacting to the picture as a whole."
                         if bg else "")),
            "heading": "Where on the face"})
    # 5. time
    if influence:
        order = np.argsort(-np.abs(np.asarray(influence)))[:3]
        when = lambda k: (f"{times[k]:.2f} s" if k < len(times) and times[k] is not None
                          else f"frame {k + 1}")
        lst = ", ".join(f"{when(k)} ({influence[k]:+.3f})" for k in order)
        k = int(order[0])
        spread = float(np.abs(influence).sum())
        share = abs(influence[k]) / spread if spread > 0 else 0.0
        facts.append({
            "id": "time",
            "tech": (f"Freeze-mode temporal occlusion (frame k replaced by k-1, clip re-scored): "
                     f"largest effects {lst} in fake-margin units; top frame holds "
                     f"{share * 100:.0f}% of total |effect|."),
            "plain": (f"Some moments counted more than others. The moment around {when(k)} "
                      f"mattered most and pushed towards {'fake' if influence[k] > 0 else 'real'}"
                      + (". The decision leaned heavily on that one moment, so a single "
                         "glitch or cut there could have swayed it." if share > 0.5 else
                         "; the rest of the clip contributed as well.")),
            "heading": "When in the video"})
    # 6. TSC measurements
    if tsc_items:
        anom = [i for i in tsc_items if i["percentile"] < 5 or i["percentile"] > 95]
        if anom:
            t = "; ".join(f"{i['name']} = {i['value']:.4f} ({i['percentile']:.0f}th pct of training "
                          f"reals, range {i['p5']:.4f}-{i['p95']:.4f})" for i in anom)
            pl = " ".join(f"{TSC_PLAIN.get(i['name'], i['name']).capitalize()} was "
                          f"{'higher' if i['percentile'] > 50 else 'lower'} than in "
                          f"{max(i['percentile'], 100 - i['percentile']):.0f}% of real videos."
                          for i in anom[:3])
        else:
            t = (f"All {len(tsc_items)} TSC descriptors inside the 5th-95th percentile of training "
                 "reals.")
            pl = ("The way fine detail flickers from frame to frame looked normal compared with "
                  "real videos. That doesn't prove the video is real; it just means this check "
                  "found nothing unusual.")
        facts.append({"id": "tsc",
                      "tech": f"Temporal spectral coherence descriptors (computed separately from the model's TSC branch, ranked against training reals): {t}",
                      "plain": pl, "heading": "Frame-to-frame flicker"})
    # 7. scope
    facts.append({
        "id": "scope",
        "tech": ("Model: FSV-Net C1 (EfficientNet-B0 spatial + FFT + SRM + TSC), trained on "
                 "Celeb-DF-v2 face swaps; identity-disjoint test AUC 0.954 [0.940, 0.967]. Untested "
                 "on fully generated video, lip-sync and other datasets; uploads are cropped by a "
                 "different face detector than the training crops."),
        "plain": ("This model learned from one collection of face-swap videos. It has not been "
                  "tested on videos made entirely by AI, on lip-sync fakes, or on very different "
                  "footage, so treat the result as a strong hint rather than a final answer."),
        "heading": "What this can't tell you"})
    return facts
