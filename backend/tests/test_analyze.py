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


def test_fuse_majority_vote():
    from app.analyze import fuse
    fake = {"decision": "FAKE", "score": 0.9, "p_fake": 0.9}
    real = {"decision": "REAL", "score": 0.8, "p_fake": 0.2}
    unc = {"decision": "UNCERTAIN", "score": 0.5, "p_fake": 0.5}
    f = fuse([fake, fake, real])
    assert f["decision"] == "FAKE" and f["votes"] == {"FAKE": 2, "REAL": 1} and f["p_fake"] == 0.9
    assert fuse([fake, real])["decision"] == "UNCERTAIN"             # tie: no majority
    assert fuse([fake, fake, unc, unc])["decision"] == "UNCERTAIN"   # half is not a majority
    f = fuse([fake, fake, {"error": "boom"}])                         # failures do not vote
    assert f["decision"] == "FAKE" and f["answered"] == 2 and f["total"] == 3
    assert fuse([{"error": "boom"}])["decision"] == "UNCERTAIN"


def _verdict_zip(make_zip, name, decision, p):
    return make_zip(name=name, media_type="image", accepts=[".png"],
                    handler_src="def predict(fp, wp):\n"
                                f"    return {{'decision':'{decision}','score':0.8,'explanation':'e',"
                                f"'details':{{'p_fake':{p}}}}}\n")


def test_analyze_all_runs_every_enabled_model_and_fuses(tmp_path, make_zip):
    reg = _reg(tmp_path)
    reg.install_zip(_verdict_zip(make_zip, "a", "FAKE", 0.9))       # first install = default
    reg.install_zip(_verdict_zip(make_zip, "b", "FAKE", 0.7))
    reg.install_zip(_verdict_zip(make_zip, "c", "REAL", 0.1))
    reg.install_zip(make_zip(name="d", media_type="image", accepts=[".png"],
                             handler_src="def predict(fp, wp):\n    raise RuntimeError('kaboom')\n"))
    off = reg.install_zip(_verdict_zip(make_zip, "e", "REAL", 0.0))
    reg.set_enabled(off["id"], False)
    f = tmp_path / "x.png"; f.write_bytes(b"\x89PNG")
    seen = []
    r = from_all(f, reg, lambda frac, msg: seen.append((frac, msg)))
    assert [m["name"] for m in r["models"]] == ["a", "b", "c", "d"]   # default first, disabled skipped
    assert r["models"][0]["is_default"] and "kaboom" in r["models"][3]["error"]
    assert r["fusion"]["decision"] == "FAKE" and r["fusion"]["answered"] == 3
    assert r["primary"]["model"] == "a" and r["primary"]["details"]["p_fake"] == 0.9
    fr = [x for x, _ in seen if x is not None]
    assert fr == sorted(fr) and seen[0][1].startswith("[1/4] Running a")


def from_all(f, reg, on_progress=None):
    from app.analyze import analyze_all
    return analyze_all(f, "x.png", reg, on_progress=on_progress)
