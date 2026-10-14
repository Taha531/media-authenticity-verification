"""Explanation layer: panel validation, the two registers, and the maths behind
the counterfactual explanations (Shapley efficiency, cache equivalence,
calibration decision-equivalence)."""
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from app.panels import clean_findings, clean_panels

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent / "Deepfake-Detection"
PLUG = BACKEND / "models" / "plugins"
IMG = PLUG / "freqnet-mlp-image-deepfake-detector"
AUD = PLUG / "aasist-speech-deepfake-detector-fine-tuned-on-modern-tts-generators-v4"


def _mod(path: Path, name: str):
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    finally:
        sys.path.pop(0)


# --- panel contract -----------------------------------------------------------

def test_new_panel_types_are_kept_and_malformed_dropped():
    good = [
        {"type": "bars", "title": "b", "items": [{"label": "x", "value": 0.3, "detail": "d"}]},
        {"type": "timeline", "title": "t", "x_label": "s", "y_label": "y",
         "points": [{"x": 0.0, "y": 0.1}], "bands": [{"from": 0.4, "to": 0.6}]},
        {"type": "regions", "title": "r", "image": "AAA",
         "regions": [{"label": "Nose", "box": [0.3, 0.4, 0.6, 0.6], "value": 1.2}]},
        {"type": "text", "title": "x", "paragraphs": ["a", "b"], "headings": ["h", ""],
         "tab": "Explanation (plain English)"},
    ]
    bad = [
        {"type": "bars", "title": "b", "items": []},
        {"type": "timeline", "title": "t", "x_label": "s", "y_label": "y", "points": [{"x": "a", "y": 1}]},
        {"type": "regions", "title": "r", "image": "AAA",
         "regions": [{"label": "N", "box": [0.6, 0.4, 0.3, 0.6], "value": 1.0}]},   # x0 > x1
        {"type": "text", "title": "x", "paragraphs": ["a"], "headings": ["h", "extra"]},
        {"type": "bars", "title": "b", "tab": 3, "items": [{"label": "x", "value": 1}]},
    ]
    d = {"panels": good + bad, "key_findings": ["one", "two"]}
    clean_panels(d)
    clean_findings(d)
    assert [p["type"] for p in d["panels"]] == ["bars", "timeline", "regions", "text"]
    assert d["key_findings"] == ["one", "two"]
    d2 = {"key_findings": "not a list"}
    clean_findings(d2)
    assert "key_findings" not in d2


# --- the two registers -------------------------------------------------------------

def test_registers_share_facts_and_avoid_overclaiming():
    N = _mod(BACKEND / "plugin_template" / "narrate.py", "narrate_t")
    facts = [{"id": "a", "tech": "z = +1.20", "plain": "It leans fake.", "heading": "H"},
             {"id": "b", "tech": "only technical", "plain": ""}]          # dropped from BOTH
    t, p = N.build(facts, "T", "P")
    assert t["evidence_ids"] == p["evidence_ids"] == ["a"]
    assert t["register"] == "technical" and p["register"] == "plain"
    with pytest.raises(ValueError):
        N.build([{"id": "x", "tech": "t", "plain": "This is definitely fake."}], "T", "P")
    assert N.chance_phrase(0.5, (0.4, 0.6), True) == "not sure enough to say either way"
    assert "9 in 10" in N.chance_phrase(0.93, (0.1, 0.7), True)
    assert "in 10" not in N.chance_phrase(0.93, (0.1, 0.7), False)    # never for uncalibrated


def test_plugin_narrate_copies_are_identical():
    ref = (BACKEND / "plugin_template" / "narrate.py").read_text()
    for d in (IMG, AUD, BACKEND / "plugins_src" / "fsvnet_video", PLUG / "fsv-net-face-swap-video"):
        assert (d / "narrate.py").read_text() == ref, d


# --- calibration --------------------------------------------------------------------

def test_reprior_keeps_every_decision():
    C = _mod(BACKEND / "plugin_template" / "calib.py", "calib_t")
    cal = {"a": 2.474, "b": 1.747, "fit_prior": 0.7459, "band": [0.271, 0.882]}
    for z in np.linspace(-4, 4, 161):
        p_val = 1 / (1 + math.exp(-(cal["a"] * z + cal["b"])))
        d_val = "F" if p_val >= 0.882 else "R" if p_val <= 0.271 else "U"
        c = C.apply(float(z), cal)
        lo, hi = c["band"]
        d_dep = "F" if c["p"] >= hi else "R" if c["p"] <= lo else "U"
        assert d_val == d_dep, z
    assert abs(C.apply(0.0, {**cal, "fit_prior": 0.5, "a": 1, "b": 0})["p"] - 0.5) < 1e-9


# --- video maths (needs the fsvnet repo + checkpoint) ---------------------------------

CKPT = REPO / "models" / "checkpoints" / "fsvnet_dfe_C1.pt"


@pytest.mark.skipif(not CKPT.exists(), reason="checkpoint not available")
def test_frame_cache_and_shapley_are_exact():
    import torch
    sys.path.insert(0, str(REPO / "src"))
    X = _mod(BACKEND / "plugins_src" / "fsvnet_video" / "fsv_xai.py", "fsv_xai_t")
    from fsvnet import Config
    from fsvnet.model import build_model
    blob = torch.load(CKPT, map_location="cpu", weights_only=False)
    cfg = Config()
    cfg.data.num_frames, cfg.data.img_size = 8, 224
    cfg.model.use_tsc, cfg.model.use_lmf, cfg.model.pretrained = True, False, False
    m = build_model(cfg)
    m.load_state_dict(blob["state_dict"], strict=False)
    m.eval()
    torch.manual_seed(0)
    clip = torch.randn(1, 8, 3, 224, 224) * 0.5
    with torch.no_grad():
        lg, _ = m(clip, lmf=None)
    full = float(lg[0, 1] - lg[0, 0])
    cache = X.FrameCache(m, clip)
    assert abs(cache.margins([list(range(8))])[0] - full) < 1e-4
    sh = X.branch_shapley(m, clip)
    assert abs(sh["full"] - full) < 1e-4
    assert abs(sum(sh["phi"]) - (sh["full"] - sh["empty"])) < 1e-5     # efficiency


# --- image / audio end to end ------------------------------------------------------

IMG_FILE = next((REPO / "seg5").glob("*.jpg"), None)


@pytest.mark.skipif(not (IMG / "weights.pt").exists() or IMG_FILE is None, reason="image plugin weights missing")
def test_image_plugin_explanations():
    H = _mod(IMG / "handler.py", "img_handler_t")
    out = H.predict(str(IMG_FILE), str(IMG / "weights.pt"))
    d = out["details"]
    assert d["evidence_errors"] == []
    types = [p["type"] for p in d["panels"]]
    assert types.count("text") == 2 and "frames" in types and "bars" in types
    n = len(d["panels"])
    clean_panels(d)
    assert len(d["panels"]) == n


@pytest.mark.skipif(not (AUD / "weights.pt").exists(), reason="audio plugin weights missing")
def test_audio_plugin_explanations(tmp_path):
    import soundfile as sf
    sr = 16000
    t = np.arange(int(5 * sr)) / sr
    sf.write(tmp_path / "a.wav", (0.2 * np.sin(2 * np.pi * 180 * t)).astype(np.float32), sr)
    H = _mod(AUD / "handler.py", "aud_handler_t")
    out = H.predict(str(tmp_path / "a.wav"), str(AUD / "weights.pt"))
    d = out["details"]
    assert d["evidence_errors"] == []
    types = [p["type"] for p in d["panels"]]
    assert {"heatmap", "bars", "timeline"} <= set(types) and types.count("text") == 2
    n = len(d["panels"])
    clean_panels(d)
    assert len(d["panels"]) == n
