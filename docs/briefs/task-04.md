# Copilot brief 4 of 12: `/api/research` and `/api/settings` (watermark)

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

### Task 4: `/api/research` and `/api/settings` (watermark)

**Files:**
- Create: `backend/app/research.py`, `backend/app/app_settings.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_research_settings.py`

**Interfaces:**
- Consumes: `settings.results_dir` (Task 2), `settings.plugins_root`, `require_admin` (existing in `main.py`).
- Produces:
  - `GET /api/research` → `{"comparison": [row…], "ablations": [row…], "calibration": [row…], "leakage": [row…], "integrity": [row…], "figures": ["name.png", …]}`. Rows are dicts keyed by the CSV header; numeric cells are floats, empty cells `null`, other cells strings.
  - `GET /api/research/figures/{name}` → the PNG, or 404.
  - `GET /api/settings` → `{"watermark_text": str}`.
  - `PUT /api/settings` (header `X-Admin-Password`) body `{"watermark_text": str}` → `{"watermark_text": str}` (trimmed). 401 bad password; 422 if longer than 80 characters, not a string, or not Latin-1 encodable.
  - Python: `load_research(results_dir: Path) -> dict`, `figure_path(results_dir: Path, name: str) -> Path | None`, `load_settings(path: Path) -> dict`, `save_settings(path: Path, watermark_text: str) -> dict`, `DEFAULT_WATERMARK`, `MAX_WATERMARK = 80`.

- [ ] **Step 1: Write the failing tests**

Create `backend/tests/test_research_settings.py`:

```python
import importlib

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def results(tmp_path):
    r = tmp_path / "results"
    (r / "comparison").mkdir(parents=True)
    (r / "visualizations").mkdir()
    (r / "comparison.csv").write_text(
        "Model,ROC-AUC,Latency (ms)\nB0,0.74,\nC3,0.63,57.9\n", encoding="utf-8")
    (r / "ablations.csv").write_text(
        "comparison,delta AUC,verdict\nC3 - B0,-0.1111,RESOLVED\n", encoding="utf-8")
    (r / "comparison" / "leakage_cost.csv").write_text(
        "Split regime,linear AUC\nleaky,0.61\n", encoding="utf-8")
    (r / "visualizations" / "roc.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
    (r / "visualizations" / "notes.txt").write_text("x", encoding="utf-8")
    return r


@pytest.fixture
def client(tmp_path, results):
    import app.config as config
    config.settings.plugins_root = tmp_path / "models"
    config.settings.results_dir = results
    config.settings.admin_password = "secret"
    config.settings.supabase_url = ""
    config.settings.supabase_key = ""
    import app.main as main
    importlib.reload(main)
    return TestClient(main.app)


def test_research_reads_csvs_and_figures(client):
    body = client.get("/api/research").json()
    assert body["comparison"] == [{"Model": "B0", "ROC-AUC": 0.74, "Latency (ms)": None},
                                  {"Model": "C3", "ROC-AUC": 0.63, "Latency (ms)": 57.9}]
    assert body["ablations"][0]["verdict"] == "RESOLVED"
    assert body["calibration"] == []                 # file missing -> empty list
    assert body["leakage"][0]["linear AUC"] == 0.61
    assert body["integrity"] == []
    assert body["figures"] == ["roc.png"]


def test_research_missing_dir_is_all_empty(client, tmp_path):
    import app.config as config
    config.settings.results_dir = tmp_path / "nope"
    body = client.get("/api/research").json()
    assert all(v == [] for v in body.values())


def test_figure_served_and_traversal_refused(client):
    r = client.get("/api/research/figures/roc.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    assert client.get("/api/research/figures/notes.txt").status_code == 404
    assert client.get("/api/research/figures/..%2Fcomparison.csv").status_code == 404
    assert client.get("/api/research/figures/missing.png").status_code == 404


def test_settings_default_then_update_persists(client):
    from app.app_settings import DEFAULT_WATERMARK
    assert client.get("/api/settings").json() == {"watermark_text": DEFAULT_WATERMARK}
    r = client.put("/api/settings", json={"watermark_text": "  CONFIDENTIAL  "},
                   headers={"X-Admin-Password": "secret"})
    assert r.status_code == 200 and r.json() == {"watermark_text": "CONFIDENTIAL"}
    import app.main as main
    importlib.reload(main)                            # fresh app instance reads the file
    assert TestClient(main.app).get("/api/settings").json() == {"watermark_text": "CONFIDENTIAL"}


def test_settings_empty_text_allowed(client):
    r = client.put("/api/settings", json={"watermark_text": ""},
                   headers={"X-Admin-Password": "secret"})
    assert r.status_code == 200 and r.json() == {"watermark_text": ""}


def test_settings_requires_password(client):
    assert client.put("/api/settings", json={"watermark_text": "x"}).status_code == 401
    assert client.put("/api/settings", json={"watermark_text": "x"},
                      headers={"X-Admin-Password": "wrong"}).status_code == 401


@pytest.mark.parametrize("value", ["x" * 81, 123, "Deepfake 🔍", "ಪರಿಶೀಲನೆ"])
def test_settings_rejects_bad_text(client, value):
    # Review Focus 3: text the PDF fonts cannot draw is refused, not saved
    r = client.put("/api/settings", json={"watermark_text": value},
                   headers={"X-Admin-Password": "secret"})
    assert r.status_code == 422
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_research_settings.py -q`
Expected: FAIL (404s / `ModuleNotFoundError: app.app_settings`).

- [ ] **Step 3: Implement `backend/app/research.py`**

```python
"""Read-only access to Surya's result tables and figures for the models page."""
from __future__ import annotations

import csv
import math
from pathlib import Path

FILES = {
    "comparison": "comparison.csv",
    "ablations": "ablations.csv",
    "calibration": "calibration.csv",
    "leakage": "comparison/leakage_cost.csv",
    "integrity": "comparison/evaluation_integrity.csv",
}


def _cell(v):
    if v is None or v.strip() == "":
        return None
    try:
        f = float(v)
    except ValueError:
        return v
    return f if math.isfinite(f) else None


def _figures_dir(results_dir: Path) -> Path:
    return Path(results_dir) / "visualizations"


def load_research(results_dir: Path) -> dict:
    out = {}
    for key, rel in FILES.items():
        p = Path(results_dir) / rel
        if not p.is_file():
            out[key] = []
            continue
        with p.open(encoding="utf-8", newline="") as f:
            out[key] = [{k: _cell(v) for k, v in row.items()} for row in csv.DictReader(f)]
    fig = _figures_dir(results_dir)
    out["figures"] = sorted(p.name for p in fig.glob("*.png")) if fig.is_dir() else []
    return out


def figure_path(results_dir: Path, name: str) -> Path | None:
    """Only a bare *.png name that is actually listed in the folder is served."""
    fig = _figures_dir(results_dir)
    if Path(name).name != name or not name.endswith(".png") or not fig.is_dir():
        return None
    allowed = {p.name for p in fig.glob("*.png")}
    return fig / name if name in allowed else None
```

- [ ] **Step 4: Implement `backend/app/app_settings.py`**

```python
"""App-wide settings editable from the admin panel (currently: the PDF watermark)."""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT_WATERMARK = "PESU C-ISFCR · Media Authenticity Verification"
MAX_WATERMARK = 80


def load_settings(path: Path) -> dict:
    data = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
    wm = data.get("watermark_text") if isinstance(data, dict) else None
    return {"watermark_text": wm if isinstance(wm, str) else DEFAULT_WATERMARK}


def save_settings(path: Path, watermark_text: str) -> dict:
    s = {"watermark_text": watermark_text.strip()}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)                     # atomic: never a half-written settings file
    return s
```

- [ ] **Step 5: Add the routes to `backend/app/main.py`**

Change the imports at the top: replace

```python
from fastapi.responses import JSONResponse
from pydantic import BaseModel
```

with

```python
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator
```

and add after `from .analyze import analyze_file`:

```python
from .app_settings import MAX_WATERMARK, load_settings, save_settings
from .research import figure_path, load_research
```

Append to the end of the file:

```python
@app.get("/api/research")
def research():
    return load_research(settings.results_dir)


@app.get("/api/research/figures/{name}")
def research_figure(name: str):
    p = figure_path(settings.results_dir, name)
    if p is None:
        raise HTTPException(status_code=404, detail="no such figure")
    return FileResponse(p, media_type="image/png")


def _settings_path():
    return settings.plugins_root / "settings.json"


class SettingsBody(BaseModel):
    watermark_text: str = Field(max_length=MAX_WATERMARK)

    @field_validator("watermark_text")
    @classmethod
    def pdf_drawable(cls, v: str) -> str:
        try:
            v.encode("latin-1")
        except UnicodeEncodeError:
            raise ValueError("use Latin characters only: the PDF's built-in fonts "
                             "cannot draw emoji or non-Latin scripts")
        return v


@app.get("/api/settings")
def get_settings():
    return load_settings(_settings_path())


@app.put("/api/settings")
def put_settings(body: SettingsBody, x_admin_password: str | None = Header(default=None)):
    require_admin(x_admin_password)
    return save_settings(_settings_path(), body.watermark_text)
```

Note: FastAPI validates the body before the handler runs, so a bad body without a password returns 422 rather than 401. That is acceptable (no data is written either way); the tests send the password when checking 422.

- [ ] **Step 6: Run the tests**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_research_settings.py -q` → all pass.
Run: `cd backend && .venv/Scripts/python.exe -m pytest -q` → all pass.

- [ ] **Step 7: Commit**

```bash
git add backend/app/research.py backend/app/app_settings.py backend/app/main.py backend/tests/test_research_settings.py
git commit -m "feat(backend): research data + figures endpoints and admin-editable watermark setting" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

When done, reply with: the files you changed, the test/lint/build output (last lines), and the commit hash.
