import json
import zipfile
from app.registry import Registry
from app.local_store import LocalStore

NAME = "Modèle — détection vidéo"   # em-dash + accents, real UTF-8 bytes in the zip


def test_non_ascii_manifest_name_survives_install(tmp_path):
    manifest = {"name": NAME, "version": "1.0", "media_type": "video",
                "accepts": [".mp4"], "entrypoint": "handler.py:predict",
                "weights": "weights.bin"}
    z = tmp_path / "m.zip"
    with zipfile.ZipFile(z, "w") as zf:
        # ensure_ascii=False + utf-8: the bytes in the zip are genuinely non-ASCII
        zf.writestr("manifest.json",
                    json.dumps(manifest, ensure_ascii=False).encode("utf-8"))
        zf.writestr("handler.py",
                    "def predict(file_path, weights_path):\n"
                    "    return {'decision':'REAL','score':0.5,"
                    "'explanation':'ok','details':{}}\n")
        zf.writestr("weights.bin", b"\x00")

    reg = Registry(LocalStore(tmp_path / "reg.json"), tmp_path / "plugins")
    reg.install_zip(z)
    assert reg.installed()[0]["name"] == NAME          # round-trips unchanged
    assert reg.default_for("video")["name"] == NAME


def test_non_ascii_plugin_error_survives_the_stderr_pipe(tmp_path):
    """Replaces the explanation test, which could never fail: json.dumps defaults to
    ensure_ascii=True, so the stdout channel is ASCII by construction. stderr is not."""
    import pytest
    from app.runner import run_plugin, PluginRunError
    p = tmp_path / "p"
    p.mkdir()
    (p / "manifest.json").write_text(json.dumps(
        {"name": "t", "version": "1.0", "media_type": "image", "accepts": [".png"],
         "entrypoint": "handler.py:predict", "weights": "w.bin"}), encoding="utf-8")
    (p / "handler.py").write_text(
        "def predict(file_path, weights_path):\n"
        "    raise RuntimeError('échec du modèle 模型 — fin')\n", encoding="utf-8")
    (p / "w.bin").write_bytes(b"\x00")

    with pytest.raises(PluginRunError) as ei:
        run_plugin(p, tmp_path / "any.png")
    line = [l for l in ei.value.stderr_tail.splitlines() if "RuntimeError" in l][-1]
    assert line.strip() == "RuntimeError: échec du modèle 模型 — fin"