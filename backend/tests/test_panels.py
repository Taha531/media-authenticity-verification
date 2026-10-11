import json
from pathlib import Path

from app.panels import clean_panels
from app.runner import run_plugin

FRAMES = {"type": "frames", "title": "Grad-CAM", "caption": "c",
          "frames": [{"t": 0.5, "image": "aGk=", "overlay": "aGk=", "intensity": 0.3},
                     {"t": None, "image": "aGk=", "overlay": "aGk=", "intensity": 0.0}]}
HEAT = {"type": "heatmap", "title": "TSC", "caption": "c",
        "z": [[0.1, 0.2], [0.3, 0.4]], "x_label": "x", "y_label": "y"}
MEAS = {"type": "measurements", "title": "M", "caption": "c",
        "items": [{"name": "a", "value": 1.0, "p5": 0.5, "p95": 2.0, "percentile": 40.0,
                   "meaning": "m", "why": "w"},
                  {"name": "b", "value": 2.0, "p5": None, "p95": None, "percentile": None,
                   "meaning": "", "why": ""}]}
TEXT = {"type": "text", "title": "Why", "paragraphs": ["one", "two"]}


def test_valid_panels_are_kept_in_order():
    d = {"panels": [FRAMES, HEAT, MEAS, TEXT]}
    clean_panels(d)
    assert [p["type"] for p in d["panels"]] == ["frames", "heatmap", "measurements", "text"]


def test_no_panels_key_is_left_alone():
    d = {"p_fake": 0.4}
    clean_panels(d)
    assert d == {"p_fake": 0.4}


def test_non_list_panels_removed():
    d = {"panels": "oops"}
    clean_panels(d)
    assert "panels" not in d


def test_malformed_panels_dropped_valid_kept(capsys):
    bad = [
        {"type": "mystery", "title": "?"},                                  # unknown type
        {"type": "text", "paragraphs": ["x"]},                              # no title
        {"type": "heatmap", "title": "t", "z": [[1, 2], [3]], "x_label": "x", "y_label": "y"},  # ragged
        {"type": "heatmap", "title": "t", "z": [], "x_label": "x", "y_label": "y"},             # empty
        {"type": "frames", "title": "t", "frames": [{"image": "a", "overlay": "b"}]},          # no intensity
        {"type": "measurements", "title": "t", "items": [{"name": "a", "value": "1"}]},        # str value
        "not a dict",
    ]
    d = {"panels": bad + [TEXT]}
    clean_panels(d)
    assert d["panels"] == [TEXT]
    assert "dropped" in capsys.readouterr().err


def test_non_finite_numbers_are_rejected():
    nan_heat = dict(HEAT, z=[[float("nan"), 1.0]])
    inf_meas = dict(MEAS, items=[dict(MEAS["items"][0], value=float("inf"))])
    bool_frames = dict(FRAMES, frames=[dict(FRAMES["frames"][0], intensity=True)])
    d = {"panels": [nan_heat, inf_meas, bool_frames]}
    clean_panels(d)
    assert d["panels"] == []


def _plugin(dirpath: Path, handler_src: str):
    dirpath.mkdir(parents=True, exist_ok=True)
    (dirpath / "manifest.json").write_text(json.dumps(
        {"name": "t", "version": "1.0", "media_type": "image", "accepts": [".png"],
         "entrypoint": "handler.py:predict", "weights": "w.bin"}), encoding="utf-8")
    (dirpath / "handler.py").write_text(handler_src, encoding="utf-8")
    (dirpath / "w.bin").write_bytes(b"\x00")


def test_runner_drops_nan_panel_but_keeps_verdict(tmp_path):
    # Review Focus 1: a NaN inside a panel must not break the analysis
    _plugin(tmp_path / "p", (
        "def predict(file_path, weights_path):\n"
        "    return {'decision': 'FAKE', 'score': 0.8, 'explanation': 'e',\n"
        "            'details': {'panels': [\n"
        "                {'type': 'text', 'title': 'ok', 'paragraphs': ['fine']},\n"
        "                {'type': 'heatmap', 'title': 'bad', 'z': [[float('nan')]],\n"
        "                 'x_label': 'x', 'y_label': 'y'}]}}\n"))
    out = run_plugin(tmp_path / "p", tmp_path / "any.png")
    assert out["decision"] == "FAKE"
    assert [p["title"] for p in out["details"]["panels"]] == ["ok"]
    json.dumps(out, allow_nan=False)   # must be strictly serialisable
