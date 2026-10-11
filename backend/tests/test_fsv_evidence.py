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
