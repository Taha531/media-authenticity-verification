from pathlib import Path
from app.registry import Registry
from app.local_store import LocalStore
from app.analyze import analyze_file


def _reg(tmp_path) -> Registry:
    return Registry(LocalStore(tmp_path / "reg.json"), tmp_path / "plugins")


def test_unsupported_type(tmp_path):
    r = analyze_file(tmp_path / "f.txt", "f.txt", _reg(tmp_path))
    assert r["error"] == "unsupported_type"


def test_no_model_for_type(tmp_path, make_zip):
    reg = _reg(tmp_path)
    reg.install_zip(make_zip(name="img", media_type="image", accepts=[".png"]))
    r = analyze_file(tmp_path / "v.mp4", "v.mp4", reg)
    assert r["error"] == "no_model" and r["media_type"] == "video"


def test_routes_and_returns_verdict(tmp_path, make_zip):
    reg = _reg(tmp_path)
    reg.install_zip(make_zip(
        name="img", media_type="image", accepts=[".png"],
        handler_src="def predict(fp, wp):\n"
                    "    return {'decision':'FAKE','score':0.8,'explanation':'e','details':{}}\n"))
    f = tmp_path / "x.png"; f.write_bytes(b"\x89PNG")
    r = analyze_file(f, "x.png", reg)
    assert r["decision"] == "FAKE" and r["model"] == "img" and r["media_type"] == "image"


def test_model_failure_surfaced(tmp_path, make_zip):
    reg = _reg(tmp_path)
    reg.install_zip(make_zip(
        name="img", media_type="image", accepts=[".png"],
        handler_src="def predict(fp, wp):\n    raise RuntimeError('kaboom')\n"))
    f = tmp_path / "x.png"; f.write_bytes(b"\x89PNG")
    r = analyze_file(f, "x.png", reg)
    assert r["error"] == "model_failed" and "kaboom" in r["message"]
