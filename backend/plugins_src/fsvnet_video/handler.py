"""FSV-Net face-swap video detector, wrapped as a plugin.

Reuses the project's `fsvnet` package, found via the FSVNET_SRC env var that the
app's runner injects. Landmark-free: uses a checkpoint whose LMF branch is off
(B0 or C1), because an arbitrary upload carries no 81-point landmarks.
"""
import os
import sys

import numpy as np

N_FRAMES = 16
UNCERTAIN_LO, UNCERTAIN_HI = 0.45, 0.55


def _progress(fraction, message):
    """Live status for the app: the runner forwards '[progress] <0-1> <message>' stderr lines."""
    print(f"[progress] {fraction:.2f} {message}", file=sys.stderr, flush=True)


def _ensure_fsvnet_on_path():
    src = os.environ.get("FSVNET_SRC")
    if not src:
        raise RuntimeError("FSVNET_SRC is not set; cannot import the fsvnet package")
    if src not in sys.path:
        sys.path.insert(0, src)


def _read_frames_cv2(path, want):
    """OpenCV fallback: seeks frame by frame (slow on long high-resolution video)."""
    import cv2
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise RuntimeError("video could not be decoded (codec/corruption)")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    frames, times = [], []
    idxs = (np.unique(np.linspace(0, total - 1, min(want, total)).astype(int))
            if total > 0 else range(want))
    n_want = len(idxs)
    for k, i in enumerate(idxs):
        _progress(0.02 + 0.45 * k / max(n_want, 1), f"Decoding frame {k + 1} of {n_want}")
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


def _ffmpeg_exe():
    import shutil
    exe = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not exe and os.path.exists("C:/ffmpeg/bin/ffmpeg.exe"):  # this laptop's install
        exe = "C:/ffmpeg/bin/ffmpeg.exe"
    return exe


def _read_frames(path, want):
    """Returns (frames (T,H,W,3) RGB uint8, times list[float | None]).

    Same evenly spaced frame indices as before, but each frame is pulled by ffmpeg with
    a fast input seek, a few in parallel: seconds instead of minutes on long 1440p/60fps
    clips, where OpenCV re-decodes from the start for every seek. Falls back to OpenCV
    when ffmpeg is missing or the container reports no frame count / fps."""
    import cv2
    exe = _ffmpeg_exe()
    cap = cv2.VideoCapture(path)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    cap.release()
    if not exe or total <= 0 or fps <= 0:
        return _read_frames_cv2(path, want)

    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    idxs = np.unique(np.linspace(0, total - 1, min(want, total)).astype(int))
    n_want = len(idxs)
    done = [0]

    def decode_at(t):
        cmd = [exe, "-v", "error", "-ss", f"{max(t, 0.0):.3f}", "-i", path,
               "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"]
        out = subprocess.run(cmd, capture_output=True, timeout=120,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        return cv2.imdecode(np.frombuffer(out, np.uint8), cv2.IMREAD_COLOR) if out else None

    def grab(i):
        img = decode_at(int(i) / fps)
        if img is None:                  # the last index can sit past the stream's end
            img = decode_at(int(i) / fps - 0.5)
        done[0] += 1
        _progress(0.02 + 0.45 * done[0] / n_want, f"Decoded frame {done[0]} of {n_want}")
        return i, img

    _progress(0.02, f"Decoding {n_want} frames with ffmpeg")
    with ThreadPoolExecutor(max_workers=4) as pool:
        got = list(pool.map(grab, idxs))
    frames = [cv2.cvtColor(img, cv2.COLOR_BGR2RGB) for _, img in got if img is not None]
    times = [round(int(i) / fps, 3) for i, img in got if img is not None]
    if not frames:
        return _read_frames_cv2(path, want)        # ffmpeg could not read it; try OpenCV
    if len({f.shape for f in frames}) != 1:
        raise RuntimeError("decoded frames have inconsistent sizes")
    return np.stack(frames), times


def _verdict(p_fake, band=(UNCERTAIN_LO, UNCERTAIN_HI)):
    """(decision, score). UNCERTAIN reports max(p, 1-p): a near coin-flip stays near 0.5."""
    lo, hi = band
    if p_fake < lo:
        return "REAL", 1.0 - p_fake
    if p_fake > hi:
        return "FAKE", p_fake
    return "UNCERTAIN", max(p_fake, 1.0 - p_fake)


def _evidence(model, clip, small, crops256, times, decision, p_fake, use_tsc, margin, ctx):
    """(panels, errors, summary). Each piece is independent; a failure is reported,
    never raised, and never changes the verdict."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import fsv_evidence as ev
    import fsv_xai as xai
    from fsvnet.dataset_frames import normalise

    panels, errors, items = [], [], []
    cams = influence = sh = occ = None
    frames_panel = None
    try:
        _progress(0.64, "Computing Grad-CAM heatmaps")
        cams = ev.gradcam(model, clip)
        frames_panel = ev.frames_panel(small, cams, times)
        panels.append(frames_panel)
    except Exception as e:
        errors.append(f"Grad-CAM unavailable: {type(e).__name__}: {e}")
    try:
        _progress(0.70, "Measuring which frames drove the verdict")
        influence = xai.frame_influence(model, clip)["influence"]
        panels.append(xai.timeline_panel(influence, times))
        if frames_panel is not None:
            for f, v in zip(frames_panel["frames"], influence):
                f["score"] = round(float(v), 4)
    except Exception as e:
        errors.append(f"Frame influence unavailable: {type(e).__name__}: {e}")
    try:
        _progress(0.74, "Attributing the verdict to the forensic branches")
        sh = xai.branch_shapley(model, clip)
        panels.append(xai.shapley_panel(sh))
    except Exception as e:
        errors.append(f"Branch attribution unavailable: {type(e).__name__}: {e}")
    try:
        _progress(0.78, "Blurring face regions to see which ones matter")
        occ = xai.region_occlusion(
            model, small, normalise, margin, cams,
            on_step=lambda i, n: _progress(0.78 + 0.10 * i / n, f"Blurred {i} of {n} face regions"))
        # the boxes are blurred in every frame, so draw them on a typical frame
        # (the middle one), not on an outlier such as a scene cut
        k = len(small) // 2
        t = times[k] if k < len(times) else None
        label = f"frame {k + 1}" + (f" ({t:.2f} s)" if t is not None else "")
        overlay = frames_panel["frames"][k]["overlay"] if frames_panel else None
        panels.append(xai.regions_panel(small[k], overlay, occ, label, decision))
    except Exception as e:
        errors.append(f"Face-region analysis unavailable: {type(e).__name__}: {e}")
    try:
        _progress(0.88, "Measuring temporal frequency patterns (TSC)")
        reference = ev.load_reference(os.environ.get("FSVNET_RESULTS", ""))
        tsc, items, note = ev.tsc_panels(crops256, reference)
        panels.extend(tsc)
        if note:
            errors.append(note)
    except Exception as e:
        errors.append(f"TSC evidence unavailable: {type(e).__name__}: {e}")
    try:
        _progress(0.96, "Writing the technical and plain-English explanations")
        import narrate
        facts = xai.narration_facts(decision, p_fake, ctx["p_raw"], margin, ctx["band"],
                                    ctx["cal"], ctx["face_ratio"], len(small), sh, occ,
                                    influence, times, items)
        panels.extend(narrate.build(facts, "Technical explanation",
                                    "What this result means, in plain English"))
    except Exception as e:
        errors.append(f"Explanation unavailable: {type(e).__name__}: {e}")
        try:
            panels.append(ev.explanation_panel(decision, p_fake, use_tsc, items))
        except Exception:
            pass
    summary = []
    try:
        summary = xai.summary_points(decision, p_fake, sh, occ, influence, times)
    except Exception as e:
        errors.append(f"Summary unavailable: {type(e).__name__}: {e}")
    return panels, errors, summary


def predict(file_path: str, weights_path: str) -> dict:
    _progress(0.01, "Loading PyTorch and the FSV-Net code")
    _ensure_fsvnet_on_path()
    import cv2
    import torch
    from fsvnet import Config
    from fsvnet.model import build_model
    from fsvnet.dataset_frames import normalise
    from fsvnet.faces import build_detector, crop_clip

    frames, times = _read_frames(file_path, N_FRAMES)
    _progress(0.48, f"Detecting faces in {len(frames)} frames")
    det = build_detector("auto")
    cropped = crop_clip(frames, det, img_size=256, margin=0.30, detect_every=8)
    face_ratio = float(cropped.face_ratio)

    _progress(0.55, f"Faces found in {face_ratio * 100:.0f}% of checked frames; loading FSV-Net")
    blob = torch.load(weights_path, map_location="cpu", weights_only=False)
    use_tsc = bool(blob.get("use_tsc", False))
    use_lmf = bool(blob.get("use_lmf", False))
    if use_lmf:
        raise RuntimeError(
            "this checkpoint needs the landmark (LMF) branch, which requires "
            "81-point landmarks an arbitrary upload does not carry; "
            "install a landmark-free checkpoint (B0 or C1) instead")
    cfg = Config()
    cfg.data.num_frames, cfg.data.img_size = len(cropped.frames), 224
    cfg.model.use_tsc, cfg.model.use_lmf = use_tsc, False
    cfg.model.pretrained = False
    model = build_model(cfg)
    sd = blob["state_dict"] if "state_dict" in blob else blob
    missing, unexpected = model.load_state_dict(sd, strict=False)
    if missing or unexpected:
        raise RuntimeError(
            "checkpoint does not match the built architecture "
            f"(missing={sorted(missing)[:5]}, unexpected={sorted(unexpected)[:5]}); "
            "refusing to report a verdict from a partially loaded model")
    model.eval()

    small = np.stack([cv2.resize(f, (224, 224), interpolation=cv2.INTER_AREA)
                      for f in cropped.frames])
    clip = normalise(small)[None]
    _progress(0.6, f"Running FSV-Net on {len(cropped.frames)} face crops")
    with torch.no_grad():
        logits, _ = model(clip, lmf=None)
    margin = float(logits[0, 1] - logits[0, 0])
    p_raw = float(torch.softmax(logits, dim=1)[0, 1])

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import fsv_xai as xai
    cal = None
    try:
        cal = xai.load_calibration(os.path.dirname(os.path.abspath(weights_path)))
    except Exception as e:                       # a broken file must not silently pass
        print(f"[calibration] ignored: {e}", file=sys.stderr)
    if cal is not None:
        c = xai.calibrated(margin, cal)
        p_fake, band = c["p"], c["band"]
    else:
        p_fake, band = p_raw, [UNCERTAIN_LO, UNCERTAIN_HI]

    decision, score = _verdict(p_fake, band)

    channels = "spatial + frequency + SRM" + (" + temporal coherence (TSC)" if use_tsc else "")
    caveat = ("" if face_ratio >= 0.6 else
              f" A face was found in only {face_ratio*100:.0f}% of sampled frames, "
              "so treat this as unreliable.")
    verdict_txt = (f"Verdict: {decision}: the probability sits inside the undecided band "
                   f"({band[0]:.2f}–{band[1]:.2f}), so no side is claimed."
                   if decision == "UNCERTAIN" else
                   f"Verdict: {decision}.")
    cal_txt = (" The probability is calibrated on held-out Celeb-DF-v2 identities and assumes "
               "a real and a fake upload are equally likely." if cal is not None else "")
    explanation = (
        f"FSV-Net analysed {len(cropped.frames)} sampled frames using {channels}. "
        f"Estimated probability of face-swap manipulation: {p_fake:.2f}. "
        f"{verdict_txt}{caveat}{cal_txt} "
        "Trained on Celeb-DF-v2 face swaps; treat other manipulation types "
        "(fully AI-generated video, lip-sync) as untested."
    )
    details = {"p_fake": round(p_fake, 4), "p_fake_raw": round(p_raw, 4),
               "fake_margin": round(margin, 4),
               "face_ratio": round(face_ratio, 3),
               "use_tsc": use_tsc, "frames": len(cropped.frames),
               "uncertain_band": [round(band[0], 4), round(band[1], 4)]}
    if cal is not None:
        details["calibration"] = {k: cal[k] for k in
                                  ("method", "a", "b", "fit_prior", "deploy_prior",
                                   "fit_split", "test_selective_accuracy", "test_coverage")
                                  if k in cal}
    if os.environ.get("FSV_EVIDENCE", "1") != "0":
        panels, errors, summary = _evidence(model, clip, small, cropped.frames, times,
                                            decision, p_fake, use_tsc, margin,
                                            {"p_raw": p_raw, "band": band, "cal": cal,
                                             "face_ratio": face_ratio})
        details["panels"] = panels
        details["evidence_errors"] = errors
        if summary:
            details["key_findings"] = summary
    return {
        "decision": decision,
        "score": round(float(score), 4),
        "explanation": explanation,
        "details": details,
    }
