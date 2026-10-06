import json
from pathlib import Path
import pytest
from app.runner import run_plugin, PluginRunError


def _make_plugin(dirpath: Path, handler_src: str):
    dirpath.mkdir(parents=True, exist_ok=True)
    (dirpath / "manifest.json").write_text(json.dumps(
        {"name": "t", "version": "1.0", "media_type": "image",
         "accepts": [".png"], "entrypoint": "handler.py:predict",
         "weights": "w.bin"}))
    (dirpath / "handler.py").write_text(handler_src)
    (dirpath / "w.bin").write_bytes(b"\x00")


def test_runs_handler_and_returns_dict(tmp_path):
    _make_plugin(tmp_path / "p", (
        "def predict(file_path, weights_path):\n"
        "    return {'decision':'FAKE','score':0.9,'explanation':'e','details':{}}\n"))
    out = run_plugin(tmp_path / "p", tmp_path / "any.png")
    assert out["decision"] == "FAKE" and out["score"] == 0.9


def test_handler_exception_becomes_PluginRunError(tmp_path):
    _make_plugin(tmp_path / "p", (
        "def predict(file_path, weights_path):\n"
        "    raise ValueError('boom')\n"))
    with pytest.raises(PluginRunError) as ei:
        run_plugin(tmp_path / "p", tmp_path / "any.png")
    assert "boom" in ei.value.stderr_tail


def test_bad_return_shape_rejected(tmp_path):
    _make_plugin(tmp_path / "p", (
        "def predict(file_path, weights_path):\n"
        "    return {'decision':'MAYBE','score':2,'explanation':'e','details':{}}\n"))
    with pytest.raises(PluginRunError):
        run_plugin(tmp_path / "p", tmp_path / "any.png")


def test_timeout_becomes_PluginRunError(tmp_path):
    _make_plugin(tmp_path / "p", (
        "import time\n"
        "def predict(file_path, weights_path):\n"
        "    time.sleep(30)\n"))
    with pytest.raises(PluginRunError) as ei:
        run_plugin(tmp_path / "p", tmp_path / "any.png", timeout=2)
    assert "time limit" in str(ei.value)


def test_handler_stdout_noise_does_not_corrupt_result(tmp_path):
    # a plugin's libraries may print to stdout; the JSON channel must survive it
    _make_plugin(tmp_path / "p", (
        "import sys\n"
        "print('loading model weights...')\n"
        "def predict(file_path, weights_path):\n"
        "    print('[info] chatty library on stdout')\n"
        "    sys.stdout.write('more noise\\n')\n"
        "    return {'decision':'REAL','score':0.4,'explanation':'e','details':{}}\n"))
    out = run_plugin(tmp_path / "p", tmp_path / "any.png")
    assert out["decision"] == "REAL" and out["score"] == 0.4
