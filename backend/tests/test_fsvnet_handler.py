from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parents[2] / "Deepfake-Detection"
SRC = REPO / "src"
CKPT = REPO / "models" / "checkpoints" / "fsvnet_dfe_C1.pt"
CLIP = next((REPO / "demo_clips" / "real").glob("*.mp4"), None)

pytestmark = pytest.mark.skipif(
    not (SRC.exists() and CKPT.exists() and CLIP is not None),
    reason="fsvnet repo, checkpoint, or demo clip not available")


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
