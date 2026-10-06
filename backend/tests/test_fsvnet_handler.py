from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parents[2] / "Deepfake-Detection"
SRC = REPO / "src"
CKPT = REPO / "models" / "checkpoints" / "fsvnet_dfe_C1.pt"
CLIP = next((REPO / "demo_clips" / "real").glob("*.mp4"), None)

pytestmark = pytest.mark.skipif(
    not (SRC.exists() and CKPT.exists() and CLIP is not None),
    reason="fsvnet repo, checkpoint, or demo clip not available")


def test_video_handler_returns_valid_verdict(monkeypatch):
    monkeypatch.setenv("FSVNET_SRC", str(SRC))
    import importlib.util
    hp = Path(__file__).resolve().parents[1] / "plugins_src" / "fsvnet_video" / "handler.py"
    spec = importlib.util.spec_from_file_location("fsv_handler", hp)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    out = mod.predict(str(CLIP), str(CKPT))
    assert out["decision"] in {"FAKE", "REAL", "UNCERTAIN"}
    assert 0.0 <= out["score"] <= 1.0 and isinstance(out["explanation"], str)