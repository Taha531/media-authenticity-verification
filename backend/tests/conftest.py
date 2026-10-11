import json, zipfile
from pathlib import Path
import pytest


def make_plugin_zip(dest: Path, name: str, media_type: str, accepts: list[str],
                    handler_src: str = "def predict(file_path, weights_path):\n"
                                       "    return {'decision':'REAL','score':0.5,"
                                       "'explanation':'x','details':{}}\n") -> Path:
    manifest = {"name": name, "version": "1.0", "media_type": media_type,
                "accepts": accepts, "entrypoint": "handler.py:predict",
                "weights": "weights.bin"}
    with zipfile.ZipFile(dest, "w") as z:
        z.writestr("manifest.json", json.dumps(manifest))
        z.writestr("handler.py", handler_src)
        z.writestr("weights.bin", b"\x00\x01")
    return dest


@pytest.fixture
def make_zip(tmp_path):
    def _mk(name="M", media_type="image", accepts=(".png",), **kw):
        return make_plugin_zip(tmp_path / f"{name}.zip", name, media_type,
                               list(accepts), **kw)
    return _mk


@pytest.fixture(autouse=True)
def no_real_supabase(monkeypatch):
    """Tests must never reach the real Supabase project configured in backend/.env."""
    import app.config as config
    monkeypatch.setattr(config.settings, "supabase_url", "")
    monkeypatch.setattr(config.settings, "supabase_key", "")
