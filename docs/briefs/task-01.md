# Copilot brief 1 of 12: Panel contract — validation in the runner + docs

You are implementing one task of a larger plan in this repository (branch `feat/media-auth-app`). Do exactly this task, nothing from other tasks. Follow every step in order, run every command shown, and do not skip the tests. If a step's expected output does not match, stop and report what you saw instead of improvising.

Full context, if needed: `docs/specs/2026-10-11-ui-redesign-and-evidence-panels-design.md` and `docs/superpowers/plans/2026-10-11-ui-redesign-and-evidence-panels.md`.

## Global Constraints

- **Honesty rule:** never show a fabricated verdict, number or explanation. Missing evidence is shown as missing (omitted panel + note), never filled with placeholder values.
- Grad-CAM must always be captioned as "which regions drove the spatial branch's score", never "where the fake is".
- The models page states plainly that the proposed C3 scores lower ROC-AUC than the B0 baseline.
- **Next.js 16 is newer than your training data.** Before writing frontend code, read the relevant guide in `frontend/node_modules/next/dist/docs/` (see `frontend/AGENTS.md`). Use the App Router only.
- Tailwind CSS **v4** (CSS-first config in `app/globals.css`, no `tailwind.config.js`).
- The only new npm dependency allowed is `motion@13.5.1` (exact). No chart library, no UI kit, no icon package (inline SVG only).
- The only new Python dependencies allowed: none (numpy, Pillow, torch, opencv already installed).
- Colours: navy `#0E1F58` / `#112444`, orange `#EA7F26`, teal `#2D80A6`, REAL `#2B7A78`, FAKE `#E21F25`, UNCERTAIN `#D97706`.
- Fonts: Nunito Sans (text), JetBrains Mono (numbers), via `next/font/google`.
- Every animation honours `prefers-reduced-motion`.
- Layout works at 360px phone width with a 16px side gutter and no horizontal page scroll.
- `localStorage` access is always wrapped in try/catch.
- Python files are read/written with `encoding="utf-8"`.
- Run backend tests with: `cd backend && .venv/Scripts/python.exe -m pytest -q` (all must pass; 25 passed / 1 skipped before this plan).
- Run frontend checks with: `cd frontend && npm run lint && npm run build` (both must pass).
- Commit at the end of every task on branch `feat/media-auth-app`. Every commit message ends with a blank line and `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.


---

### Task 1: Panel contract — validation in the runner + docs

**Files:**
- Create: `backend/app/panels.py`
- Modify: `backend/app/runner.py` (function `_validate`)
- Modify: `docs/MODEL_PACKAGING_GUIDE.md` (section 3.3), `backend/plugin_template/handler.py` (docstring/comment only)
- Test: `backend/tests/test_panels.py`

**Interfaces:**
- Produces: `clean_panels(details: dict) -> None` — mutates `details` in place: keeps valid panels, drops malformed ones (logged to stderr), removes `details["panels"]` entirely if it is not a list. Panel shapes (later tasks rely on these exact keys):
  - `{"type": "frames", "title": str, "caption": str, "frames": [{"t": float | None, "image": str, "overlay": str, "intensity": float}]}` — `image` = base64 JPEG (no `data:` prefix), `overlay` = base64 RGBA PNG.
  - `{"type": "heatmap", "title": str, "caption": str, "z": list[list[float]] (rectangular, non-empty), "x_label": str, "y_label": str}`
  - `{"type": "measurements", "title": str, "caption": str, "items": [{"name": str, "value": float, "p5": float | None, "p95": float | None, "percentile": float | None, "meaning": str, "why": str}]}`
  - `{"type": "text", "title": str, "caption": str, "paragraphs": list[str]}`
  - All numbers must be finite (no NaN/Infinity). `caption` may be omitted (treated as `""`).

- [ ] **Step 1: Write the failing tests**

Create `backend/tests/test_panels.py`:

```python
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
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_panels.py -q`
Expected: FAIL / ERROR with `ModuleNotFoundError: No module named 'app.panels'`.

- [ ] **Step 3: Implement `backend/app/panels.py`**

```python
"""Validate the optional `details.panels` list a plugin may return.

A malformed panel is dropped and logged to stderr. It never fails the analysis:
evidence is optional, the verdict is not."""
from __future__ import annotations

import math
import sys


def _num(x) -> bool:
    return (isinstance(x, (int, float)) and not isinstance(x, bool)
            and math.isfinite(x))


def _opt_num(x) -> bool:
    return x is None or _num(x)


def _ok_frames(p: dict) -> bool:
    fr = p.get("frames")
    return isinstance(fr, list) and len(fr) > 0 and all(
        isinstance(f, dict)
        and isinstance(f.get("image"), str)
        and isinstance(f.get("overlay"), str)
        and _num(f.get("intensity"))
        and _opt_num(f.get("t"))
        for f in fr)


def _ok_heatmap(p: dict) -> bool:
    z = p.get("z")
    if not (isinstance(z, list) and z and all(isinstance(r, list) and r for r in z)):
        return False
    if len({len(r) for r in z}) != 1:
        return False
    return (all(_num(v) for r in z for v in r)
            and isinstance(p.get("x_label"), str)
            and isinstance(p.get("y_label"), str))


def _ok_measurements(p: dict) -> bool:
    items = p.get("items")
    return isinstance(items, list) and all(
        isinstance(i, dict)
        and isinstance(i.get("name"), str)
        and _num(i.get("value"))
        and all(_opt_num(i.get(k)) for k in ("p5", "p95", "percentile"))
        and all(isinstance(i.get(k, ""), str) for k in ("meaning", "why"))
        for i in items)


def _ok_text(p: dict) -> bool:
    paras = p.get("paragraphs")
    return isinstance(paras, list) and all(isinstance(s, str) for s in paras)


CHECKS = {"frames": _ok_frames, "heatmap": _ok_heatmap,
          "measurements": _ok_measurements, "text": _ok_text}


def clean_panels(details: dict) -> None:
    if "panels" not in details:
        return
    panels = details["panels"]
    if not isinstance(panels, list):
        print("[panels] details.panels is not a list; dropped", file=sys.stderr)
        del details["panels"]
        return
    kept = []
    for i, p in enumerate(panels):
        check = CHECKS.get(p.get("type")) if isinstance(p, dict) else None
        if (check is not None and isinstance(p.get("title"), str)
                and isinstance(p.get("caption", ""), str) and check(p)):
            kept.append(p)
        else:
            kind = p.get("type") if isinstance(p, dict) else type(p).__name__
            print(f"[panels] dropped malformed panel #{i} (type={kind!r})", file=sys.stderr)
    details["panels"] = kept
```

- [ ] **Step 4: Call it from the runner**

In `backend/app/runner.py`, add the import at the top with the others:

```python
from .panels import clean_panels
```

and replace the last two lines of `_validate`:

```python
    result.setdefault("details", {})
    return result
```

with:

```python
    result.setdefault("details", {})
    if isinstance(result["details"], dict):
        clean_panels(result["details"])
    return result
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_panels.py tests/test_runner.py -q`
Expected: all PASS.

- [ ] **Step 6: Document panels for plugin authors**

In `docs/MODEL_PACKAGING_GUIDE.md`, at the end of section 3.3 (just before the `---` that precedes section 4), add:

````markdown
### 3.4 Optional evidence panels

`details` may contain a `panels` list. The app shows each panel as its own tab
in the result view. Panels are optional; a plugin without them works exactly as
before. A malformed panel is dropped (the verdict still shows). All numbers must
be finite — never put `NaN` or `Infinity` in a panel.

| `type` | Required fields | Shown as |
|---|---|---|
| `frames` | `frames`: list of `{"t": seconds or null, "image": base64 JPEG, "overlay": base64 RGBA PNG same size as image, "intensity": float}` | frame scrubber with a heat overlay and opacity slider |
| `heatmap` | `z`: rectangular list of lists of floats; `x_label`, `y_label`: str | interactive heatmap with hover values |
| `measurements` | `items`: list of `{"name", "value", "p5", "p95", "percentile", "meaning", "why"}` (`p5`/`p95`/`percentile` may be null) | bars against the 5th–95th percentile band of real data |
| `text` | `paragraphs`: list of str | plain paragraphs |

Every panel also has `"title"` (str) and `"caption"` (str, may be empty). Base64
strings carry no `data:` prefix. Example:

```python
"details": {
    "p_fake": 0.81,
    "panels": [
        {"type": "text", "title": "Why", "caption": "",
         "paragraphs": ["The 2–4 kHz band is unusually flat (97th percentile of real speech)."]}
    ]
}
```
````

In `backend/plugin_template/handler.py`, directly above the line containing `"details": {},` add:

```python
        # Optional: "details" may carry "panels" (frames / heatmap / measurements /
        # text) that the app shows as result tabs. See MODEL_PACKAGING_GUIDE.md §3.4.
```

- [ ] **Step 7: Full backend suite + commit**

Run: `cd backend && .venv/Scripts/python.exe -m pytest -q` → all pass.

```bash
git add backend/app/panels.py backend/app/runner.py backend/tests/test_panels.py docs/MODEL_PACKAGING_GUIDE.md backend/plugin_template/handler.py
git commit -m "feat(backend): optional evidence panels in plugin details, validated by the runner" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

When done, reply with: the files you changed, the test/lint/build output (last lines), and the commit hash.
