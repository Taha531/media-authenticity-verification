# Media Authenticity Verification App — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Next.js + FastAPI app over the existing FSV-Net deepfake repo that takes one uploaded media file, auto-routes it to the right ML model by type, and presents decision → certainty → explanation with a PDF download, plus an admin panel to add models as plugin zips.

**Architecture:** FastAPI backend wraps a plugin registry: each model is a package (`manifest.json` + `handler.py` + weights) installed under `backend/models/plugins/`. Uploads are routed by media type to the enabled default plugin for that type and run in an isolated subprocess. A Next.js frontend provides the branded main page and the admin panel, talking to the backend over HTTP on localhost. The repo's `src/fsvnet` code is reused unchanged by a shipped video plugin.

**Tech Stack:** Python 3.10/3.11, FastAPI, uvicorn, pytest; Next.js (App Router, TypeScript), Tailwind CSS, jsPDF; PyTorch (already used by the repo).

**Spec:** `docs/specs/2026-10-06-media-authenticity-app-design.md`

## Global Constraints

- **App root:** `C:/Users/taham/Documents/College/captstone/mainUI1` (call it `ROOT`). Backend in `ROOT/backend`, frontend in `ROOT/frontend`, existing repo in `ROOT/Deepfake-Detection`.
- **Python:** 3.10 or 3.11 (matches the repo).
- **media_type** is exactly one of `"image"`, `"video"`, `"audio"` — the routing key.
- **decision** is exactly one of `"FAKE"`, `"REAL"`, `"UNCERTAIN"`. **score** is a float in `0.0..1.0`.
- **Plugin predict signature is fixed:** `predict(file_path: str, weights_path: str) -> dict` returning `{decision, score, explanation, details}`. This contract is authoritative and documented in `docs/MODEL_PACKAGING_GUIDE.md` — do not diverge from it.
- **A plugin zip has `manifest.json` at its root** (no wrapping folder).
- **No fabricated verdicts:** no model for a type → explicit `no_model`; plugin failure → `model_failed` with detail; never a guessed decision.
- **Security scope:** trusted local/admin demo. Admin-mutating routes gated by a shared password header. Plugin code runs in a subprocess (not sandboxed) — acceptable for the demo only.
- **The repo (`Deepfake-Detection/`) is reused, never modified.**
- **Commits:** end every commit message with a blank line then `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`. Commit frequently, one per task minimum.

---

## Revision 2 — Supabase store, full CRUD, no upload persistence (READ FIRST; amends tasks below)

Where this conflicts with an original task, **Revision 2 wins**. It changes how
model metadata is stored and adds update/rename/create-name. Plugin files still
live on local disk; user uploads are still never persisted.

### R2.1 New files (add to the File Structure)
- `backend/app/store.py` — `ModelRow` dataclass, `Store` protocol, `get_store()` factory
- `backend/app/local_store.py` — `LocalStore` (registry.json; used by ALL unit tests + offline default)
- `backend/app/supabase_store.py` — `SupabaseStore` (runtime)

### R2.2 Amended Task 0
- `requirements.txt` adds: `supabase==2.11.0`
- `.env.example` adds:
  ```
  SUPABASE_URL=
  SUPABASE_SERVICE_ROLE_KEY=
  ```

### R2.3 Amended Task A2 — Registry is now `Registry(store, plugins_dir)`

Replace the A2 implementation and tests with the following. The `conftest.py`
`make_zip` fixture is unchanged.

`backend/app/store.py`:
```python
from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol


@dataclass
class ModelRow:
    id: str
    name: str
    media_type: str
    accepts: list[str]
    version: str | None
    entrypoint: str
    weights_file: str
    plugin_dir: str
    enabled: bool = True
    is_default: bool = False
    created_at: str = ""
    updated_at: str = ""


class Store(Protocol):
    def list_rows(self) -> list[ModelRow]: ...
    def get_row(self, model_id: str) -> ModelRow | None: ...
    def insert_row(self, row: ModelRow) -> None: ...
    def update_row(self, model_id: str, **fields) -> None: ...
    def delete_row(self, model_id: str) -> None: ...
    def set_default(self, media_type: str, model_id: str) -> None: ...


def get_store() -> Store:
    from .config import settings
    if settings.supabase_url and settings.supabase_key:
        from .supabase_store import SupabaseStore
        return SupabaseStore(settings.supabase_url, settings.supabase_key)
    from .local_store import LocalStore
    return LocalStore(settings.plugins_root / "registry.json")
```

`backend/app/local_store.py`:
```python
from __future__ import annotations
import json
from dataclasses import asdict
from pathlib import Path
from .store import ModelRow


class LocalStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> dict:
        return json.loads(self.path.read_text()) if self.path.exists() else {"rows": {}}

    def _save(self, data: dict) -> None:
        self.path.write_text(json.dumps(data, indent=2))

    def list_rows(self) -> list[ModelRow]:
        return [ModelRow(**r) for r in self._load()["rows"].values()]

    def get_row(self, model_id: str) -> ModelRow | None:
        r = self._load()["rows"].get(model_id)
        return ModelRow(**r) if r else None

    def insert_row(self, row: ModelRow) -> None:
        d = self._load(); d["rows"][row.id] = asdict(row); self._save(d)

    def update_row(self, model_id: str, **fields) -> None:
        d = self._load()
        if model_id in d["rows"]:
            d["rows"][model_id].update(fields); self._save(d)

    def delete_row(self, model_id: str) -> None:
        d = self._load(); d["rows"].pop(model_id, None); self._save(d)

    def set_default(self, media_type: str, model_id: str) -> None:
        d = self._load()
        for rid, r in d["rows"].items():
            if r["media_type"] == media_type:
                r["is_default"] = (rid == model_id)
        self._save(d)
```

`backend/app/registry.py` (replaces the A2 version):
```python
from __future__ import annotations
import json, re, shutil, uuid, zipfile
from datetime import datetime, timezone
from pathlib import Path
from .store import Store, ModelRow

VALID_TYPES = {"image", "video", "audio"}
REQUIRED_FIELDS = {"name", "media_type", "accepts", "entrypoint", "weights"}


class RegistryError(Exception):
    pass


def _slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "model"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Registry:
    def __init__(self, store: Store, plugins_dir: Path):
        self.store = store
        self.plugins_dir = Path(plugins_dir)
        self.plugins_dir.mkdir(parents=True, exist_ok=True)

    def _extract_validated(self, zip_path: Path, dest: Path) -> dict:
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(dest)
        mf = dest / "manifest.json"
        if not mf.exists():
            raise RegistryError("manifest.json missing at zip root")
        try:
            m = json.loads(mf.read_text())
        except json.JSONDecodeError as e:
            raise RegistryError(f"manifest.json is not valid JSON: {e}")
        missing = REQUIRED_FIELDS - m.keys()
        if missing:
            raise RegistryError(f"manifest missing fields: {sorted(missing)}")
        if m["media_type"] not in VALID_TYPES:
            raise RegistryError(f"media_type must be one of {sorted(VALID_TYPES)}")
        if not (dest / m["weights"]).exists():
            raise RegistryError(f"weights file '{m['weights']}' not in package")
        entry_file = m["entrypoint"].split(":")[0]
        if not (dest / entry_file).exists():
            raise RegistryError(f"entrypoint file '{entry_file}' not in package")
        return m

    def install_zip(self, zip_path: Path, name: str | None = None) -> dict:
        staging = self.plugins_dir / f".staging-{uuid.uuid4().hex}"
        try:
            m = self._extract_validated(zip_path, staging)
            pid = _slug(name or m["name"])
            if (self.plugins_dir / pid).exists() or self.store.get_row(pid):
                pid = f"{pid}-{uuid.uuid4().hex[:6]}"
            staging.rename(self.plugins_dir / pid)
        except RegistryError:
            shutil.rmtree(staging, ignore_errors=True); raise
        except Exception as e:
            shutil.rmtree(staging, ignore_errors=True)
            raise RegistryError(f"could not install package: {e}")
        has_default = any(r.media_type == m["media_type"] and r.is_default
                          for r in self.store.list_rows())
        row = ModelRow(id=pid, name=name or m["name"], media_type=m["media_type"],
                       accepts=m.get("accepts", []), version=m.get("version"),
                       entrypoint=m["entrypoint"], weights_file=m["weights"],
                       plugin_dir=str(self.plugins_dir / pid), enabled=True,
                       is_default=not has_default, created_at=_now(), updated_at=_now())
        self.store.insert_row(row)
        return {"id": pid, "name": row.name, "media_type": row.media_type}

    def update_zip(self, model_id: str, zip_path: Path) -> dict:
        row = self.store.get_row(model_id)
        if not row:
            raise RegistryError(f"no such model: {model_id}")
        staging = self.plugins_dir / f".upd-{uuid.uuid4().hex}"
        try:
            m = self._extract_validated(zip_path, staging)
            if m["media_type"] != row.media_type:
                raise RegistryError(f"new package media_type '{m['media_type']}' "
                                    f"differs from existing '{row.media_type}'")
            target = self.plugins_dir / model_id
            shutil.rmtree(target, ignore_errors=True)
            staging.rename(target)
        except RegistryError:
            shutil.rmtree(staging, ignore_errors=True); raise
        except Exception as e:
            shutil.rmtree(staging, ignore_errors=True)
            raise RegistryError(f"could not update package: {e}")
        self.store.update_row(model_id, accepts=m.get("accepts", []),
                              version=m.get("version"), entrypoint=m["entrypoint"],
                              weights_file=m["weights"],
                              plugin_dir=str(self.plugins_dir / model_id), updated_at=_now())
        return {"id": model_id, "media_type": row.media_type}

    def rename(self, model_id: str, name: str) -> None:
        if not self.store.get_row(model_id):
            raise RegistryError(f"no such model: {model_id}")
        self.store.update_row(model_id, name=name, updated_at=_now())

    def set_enabled(self, model_id: str, enabled: bool) -> None:
        if not self.store.get_row(model_id):
            raise RegistryError(f"no such model: {model_id}")
        self.store.update_row(model_id, enabled=enabled, updated_at=_now())

    def set_default(self, model_id: str) -> None:
        row = self.store.get_row(model_id)
        if not row:
            raise RegistryError(f"no such model: {model_id}")
        self.store.set_default(row.media_type, model_id)

    def remove(self, model_id: str) -> None:
        if not self.store.get_row(model_id):
            raise RegistryError(f"no such model: {model_id}")
        shutil.rmtree(self.plugins_dir / model_id, ignore_errors=True)
        self.store.delete_row(model_id)

    def installed(self) -> list[dict]:
        return [{"id": r.id, "name": r.name, "media_type": r.media_type,
                 "accepts": r.accepts, "enabled": r.enabled, "is_default": r.is_default}
                for r in self.store.list_rows()]

    def default_for(self, media_type: str) -> dict | None:
        for r in self.store.list_rows():
            if r.media_type == media_type and r.is_default and r.enabled:
                pdir = Path(r.plugin_dir)
                return {"id": r.id, "name": r.name, "media_type": r.media_type,
                        "path": pdir, "weights": pdir / r.weights_file,
                        "entrypoint": r.entrypoint}
        return None
```

Amended A2 tests — `backend/tests/test_registry.py` constructs the registry with a
`LocalStore`, and adds update/rename coverage:
```python
import pytest
from pathlib import Path
from app.registry import Registry, RegistryError
from app.local_store import LocalStore


def _reg(tmp_path) -> Registry:
    return Registry(LocalStore(tmp_path / "registry.json"), tmp_path / "plugins")


def test_install_list_default_enable_remove(tmp_path, make_zip):
    reg = _reg(tmp_path)
    entry = reg.install_zip(make_zip(name="img", media_type="image", accepts=[".png"]))
    assert entry["media_type"] == "image"
    items = reg.installed()
    assert len(items) == 1 and items[0]["enabled"] and items[0]["is_default"]
    assert reg.default_for("image")["id"] == entry["id"]
    reg.set_enabled(entry["id"], False)
    assert reg.default_for("image") is None
    reg.set_enabled(entry["id"], True)
    reg.remove(entry["id"])
    assert reg.installed() == [] and reg.default_for("image") is None


def test_install_with_admin_name_overrides_manifest(tmp_path, make_zip):
    reg = _reg(tmp_path)
    entry = reg.install_zip(make_zip(name="mf", media_type="image", accepts=[".png"]),
                            name="My Custom Name")
    assert entry["name"] == "My Custom Name"


def test_second_model_default_switch(tmp_path, make_zip):
    reg = _reg(tmp_path)
    a = reg.install_zip(make_zip(name="a", media_type="video", accepts=[".mp4"]))
    b = reg.install_zip(make_zip(name="b", media_type="video", accepts=[".mp4"]))
    assert reg.default_for("video")["id"] == a["id"]
    reg.set_default(b["id"])
    assert reg.default_for("video")["id"] == b["id"]


def test_update_zip_replaces_files_same_id(tmp_path, make_zip):
    reg = _reg(tmp_path)
    e = reg.install_zip(make_zip(name="m", media_type="image", accepts=[".png"]))
    new = make_zip(name="m", media_type="image", accepts=[".png", ".webp"])
    reg.update_zip(e["id"], new)
    row = [r for r in reg.installed() if r["id"] == e["id"]][0]
    assert ".webp" in row["accepts"]           # metadata updated, id unchanged


def test_update_zip_rejects_media_type_change(tmp_path, make_zip):
    reg = _reg(tmp_path)
    e = reg.install_zip(make_zip(name="m", media_type="image", accepts=[".png"]))
    with pytest.raises(RegistryError):
        reg.update_zip(e["id"], make_zip(name="m", media_type="audio", accepts=[".wav"]))


def test_rename(tmp_path, make_zip):
    reg = _reg(tmp_path)
    e = reg.install_zip(make_zip(name="m", media_type="image", accepts=[".png"]))
    reg.rename(e["id"], "Renamed")
    assert [r for r in reg.installed() if r["id"] == e["id"]][0]["name"] == "Renamed"


def test_rejects_bad_manifest(tmp_path):
    import zipfile
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("manifest.json", '{"name":"x"}')
    with pytest.raises(RegistryError):
        _reg(tmp_path).install_zip(bad)
```

Commit message for the amended A2: `feat(backend): store-backed registry with full CRUD`.

### R2.4 Amended Task A4 — `config.py` gains Supabase settings

Add to the `Settings.__init__` in `backend/app/config.py`:
```python
        self.supabase_url = os.environ.get("SUPABASE_URL", "")
        self.supabase_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
```
`analyze_file` is unchanged (it already takes a `registry`). The registry it receives is now built from a `Store` (see A5).

### R2.5 Amended Task A5 — build registry from the store; add create-name, update-zip, rename

In `backend/app/main.py`:
- Replace the registry builder:
  ```python
  from .store import get_store

  def registry() -> Registry:
      return Registry(get_store(), settings.plugins_root / "plugins")
  ```
- `POST /api/models` gains an optional admin-supplied name:
  ```python
  from fastapi import Form

  @app.post("/api/models")
  async def install_model(file: UploadFile = File(...),
                          name: str | None = Form(default=None),
                          x_admin_password: str | None = Header(default=None)):
      require_admin(x_admin_password)
      with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
          tmp.write(await file.read()); zpath = Path(tmp.name)
      try:
          entry = registry().install_zip(zpath, name=name)
      except RegistryError as e:
          raise HTTPException(status_code=400, detail=str(e))
      finally:
          zpath.unlink(missing_ok=True)
      return entry
  ```
- New `PUT /api/models/{model_id}` replaces the zip on an existing model:
  ```python
  @app.put("/api/models/{model_id}")
  async def replace_model(model_id: str, file: UploadFile = File(...),
                          x_admin_password: str | None = Header(default=None)):
      require_admin(x_admin_password)
      with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
          tmp.write(await file.read()); zpath = Path(tmp.name)
      try:
          return registry().update_zip(model_id, zpath)
      except RegistryError as e:
          raise HTTPException(status_code=400, detail=str(e))
      finally:
          zpath.unlink(missing_ok=True)
  ```
- `PATCH /api/models/{model_id}` gains `name` (rename) alongside `enabled`/`make_default`:
  ```python
  class ModelPatch(BaseModel):
      enabled: bool | None = None
      make_default: bool | None = None
      name: str | None = None

  @app.patch("/api/models/{model_id}")
  def patch_model(model_id: str, body: ModelPatch,
                  x_admin_password: str | None = Header(default=None)):
      require_admin(x_admin_password)
      reg = registry()
      try:
          if body.enabled is not None:
              reg.set_enabled(model_id, body.enabled)
          if body.make_default:
              reg.set_default(model_id)
          if body.name is not None:
              reg.rename(model_id, body.name)
      except RegistryError as e:
          raise HTTPException(status_code=404, detail=str(e))
      return {"ok": True}
  ```
- The A5 test's env-setup stays valid (no `SUPABASE_URL` set → `get_store()` returns a
  `LocalStore`). Add a test that `PUT` replaces a model's accepts and that `PATCH {name}`
  renames it. The upload POST test may now send the file with no `name` field (uses the
  manifest name).

**No-persistence reaffirmed:** `/api/analyze` writes the upload only to a
`NamedTemporaryFile` and deletes it in `finally`. Additionally, for `image`
uploads prefer decoding from memory where the handler allows it; never create an
uploads directory, never write the content anywhere else, never log it.

### R2.6 New Task A6 — `SupabaseStore` + offline-safe wiring

**Files:** Create `backend/app/supabase_store.py`; Test `backend/tests/test_supabase_store.py` (skips without creds).

`backend/app/supabase_store.py`:
```python
from __future__ import annotations
from dataclasses import asdict
from supabase import create_client
from .store import ModelRow

TABLE = "models"


class SupabaseStore:
    def __init__(self, url: str, key: str):
        self.client = create_client(url, key)

    def _row(self, d: dict) -> ModelRow:
        return ModelRow(id=d["id"], name=d["name"], media_type=d["media_type"],
                        accepts=d.get("accepts") or [], version=d.get("version"),
                        entrypoint=d["entrypoint"], weights_file=d["weights_file"],
                        plugin_dir=d["plugin_dir"], enabled=d["enabled"],
                        is_default=d["is_default"],
                        created_at=str(d.get("created_at") or ""),
                        updated_at=str(d.get("updated_at") or ""))

    def list_rows(self) -> list[ModelRow]:
        return [self._row(d) for d in self.client.table(TABLE).select("*").execute().data]

    def get_row(self, model_id: str) -> ModelRow | None:
        res = self.client.table(TABLE).select("*").eq("id", model_id).execute()
        return self._row(res.data[0]) if res.data else None

    def insert_row(self, row: ModelRow) -> None:
        self.client.table(TABLE).insert(asdict(row)).execute()

    def update_row(self, model_id: str, **fields) -> None:
        self.client.table(TABLE).update(fields).eq("id", model_id).execute()

    def delete_row(self, model_id: str) -> None:
        self.client.table(TABLE).delete().eq("id", model_id).execute()

    def set_default(self, media_type: str, model_id: str) -> None:
        # unset others of this type first to respect the partial unique index, then set this one
        self.client.table(TABLE).update({"is_default": False}).eq("media_type", media_type).execute()
        self.client.table(TABLE).update({"is_default": True}).eq("id", model_id).execute()
```

`backend/tests/test_supabase_store.py`:
```python
import os
import pytest
from app.store import ModelRow

pytestmark = pytest.mark.skipif(
    not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_ROLE_KEY")),
    reason="Supabase credentials not configured")


def test_supabase_roundtrip():
    from app.supabase_store import SupabaseStore
    s = SupabaseStore(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])
    row = ModelRow(id="pytest-tmp", name="t", media_type="image", accepts=[".png"],
                   version="1.0", entrypoint="handler.py:predict", weights_file="w.pt",
                   plugin_dir="/tmp/x", created_at="now", updated_at="now")
    try:
        s.insert_row(row)
        assert s.get_row("pytest-tmp").name == "t"
        s.update_row("pytest-tmp", name="t2")
        assert s.get_row("pytest-tmp").name == "t2"
    finally:
        s.delete_row("pytest-tmp")
    assert s.get_row("pytest-tmp") is None
```

Steps: write the store, run the suite (`python -m pytest -q` — the Supabase test
SKIPS without creds; everything else stays green), then once Taha's creds are in
`backend/.env`, run `python -m pytest tests/test_supabase_store.py -v` and record
PASS. Commit: `feat(backend): SupabaseStore for model metadata`.

### R2.7 Amended Task C4 — create-with-name + edit (replace zip) + rename in the admin UI

Extend `frontend/lib/api.ts`:
```ts
export async function uploadModel(file: File, name: string, pw: string) {
  const fd = new FormData(); fd.append("file", file); if (name) fd.append("name", name);
  const r = await fetch(`${API_BASE}/api/models`,
    { method: "POST", body: fd, headers: { "X-Admin-Password": pw } });
  if (!r.ok) throw new Error((await r.json()).detail || "upload failed");
  return r.json();
}
export async function replaceModel(id: string, file: File, pw: string) {
  const fd = new FormData(); fd.append("file", file);
  const r = await fetch(`${API_BASE}/api/models/${id}`,
    { method: "PUT", body: fd, headers: { "X-Admin-Password": pw } });
  if (!r.ok) throw new Error((await r.json()).detail || "replace failed");
  return r.json();
}
export async function renameModel(id: string, name: string, pw: string) {
  const r = await fetch(`${API_BASE}/api/models/${id}`, {
    method: "PATCH", headers: { "Content-Type": "application/json", "X-Admin-Password": pw },
    body: JSON.stringify({ name }) });
  if (!r.ok) throw new Error("rename failed");
}
```
In `app/admin/page.tsx`:
- The create form has a **name text input** plus the zip picker; it calls
  `uploadModel(file, name, pw)` (the earlier C4 single-field upload is replaced).
- Each `ModelTable` row gains **Edit** (a hidden `<input type="file">` whose change
  calls `replaceModel(m.id, file, pw)`) and **Rename** (prompt for a new name →
  `renameModel(m.id, name, pw)`), beside the existing enable/default/delete. Wire
  these as new props on `ModelTable` following the existing `onToggle`/`onDelete`
  pattern.

Commit after C4 as before; message: `feat(frontend): admin CRUD — create (named), edit zip, rename, default, delete`.

---

## File Structure

**Backend (`ROOT/backend/`)**
- `app/__init__.py` — package marker
- `app/config.py` — settings (paths, `FSVNET_SRC`, admin password) from env
- `app/media.py` — `detect_media_type(filename)`
- `app/registry.py` — `Registry` class: scan/install/enable/default/remove over `models/plugins/` + `models/registry.json`
- `app/run_plugin.py` — subprocess entry: load a plugin handler, call `predict`, print JSON
- `app/runner.py` — `run_plugin(plugin_dir, input_path)` spawns the subprocess, parses its JSON
- `app/analyze.py` — `analyze_file(path, filename)` ties media + registry + runner together
- `app/main.py` — FastAPI app + routes + CORS + admin gate
- `plugin_template/` — author scaffold (`manifest.json`, `handler.py`)
- `plugins_src/fsvnet_video/` — source of the shipped video plugin (`manifest.json`, `handler.py`)
- `scripts/install_builtin.py` — build (copy weights + zip) and install the shipped plugin(s)
- `models/plugins/.gitkeep`, `models/registry.json` (runtime; gitignored)
- `tests/` — pytest suite + `fixtures/`
- `requirements.txt`, `.env.example`

**Frontend (`ROOT/frontend/`)** — created by `create-next-app`
- `app/layout.tsx`, `app/globals.css` — shell, Tailwind, Header + Footer
- `app/page.tsx` — main page (upload → analyze → result)
- `app/admin/page.tsx` — admin panel
- `components/Header.tsx`, `Footer.tsx`, `UploadZone.tsx`, `ResultCard.tsx`, `ModelTable.tsx`
- `lib/api.ts` — fetch wrappers
- `lib/pdf.ts` — jsPDF report builder
- `public/pesu.png`, `public/pesu-isfcr.png` — logos (placeholder until Taha provides)

---

## Phase 0 — Project scaffold

### Task 0: Initialize project, git, backend env

**Files:**
- Create: `ROOT/.gitignore`, `ROOT/README.md`
- Create: `ROOT/backend/requirements.txt`, `ROOT/backend/.env.example`
- Create: `ROOT/backend/app/__init__.py`, `ROOT/backend/models/plugins/.gitkeep`

**Interfaces:**
- Produces: the project skeleton and a Python venv all later backend tasks use.

- [ ] **Step 1: Init git at the app root** (separate from the vendored repo)

```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1"
git init
```

- [ ] **Step 2: Write `.gitignore`**

```gitignore
# vendored upstream repo (has its own git history; reused in place)
/Deepfake-Detection/
# python
__pycache__/
*.pyc
.venv/
backend/.env
backend/models/plugins/*/
backend/models/registry.json
# node / next
frontend/node_modules/
frontend/.next/
# os
.DS_Store
Thumbs.db
```

- [ ] **Step 3: Write `backend/requirements.txt`**

```
fastapi==0.115.6
uvicorn[standard]==0.34.0
python-multipart==0.0.20
supabase==2.11.0
pytest==8.3.4
httpx==0.28.1
```

(Torch, opencv, etc. are provided by the repo's own environment; see Task B2 for how the video plugin finds `fsvnet`.)

- [ ] **Step 4: Write `backend/.env.example`**

```
ADMIN_PASSWORD=changeme
FSVNET_SRC=../Deepfake-Detection/src
FSVNET_CHECKPOINTS=../Deepfake-Detection/models/checkpoints
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
```

- [ ] **Step 5: Create the venv and install**

```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1/backend"
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

- [ ] **Step 6: Create package files**

`backend/app/__init__.py`: empty file.
`backend/models/plugins/.gitkeep`: empty file.

- [ ] **Step 7: Commit**

```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1"
git add .gitignore backend/requirements.txt backend/.env.example backend/app/__init__.py backend/models/plugins/.gitkeep
git commit -m "chore: scaffold project, git, backend requirements" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Phase A — Backend core (TDD)

All backend tests run from `ROOT/backend` with the venv: `.venv/Scripts/python -m pytest`.

### Task A1: Media-type detection

**Files:**
- Create: `backend/app/media.py`
- Test: `backend/tests/test_media.py`

**Interfaces:**
- Produces: `detect_media_type(filename: str) -> str | None` returning `"image"|"video"|"audio"|None`.

- [ ] **Step 1: Write the failing test**

`backend/tests/test_media.py`:
```python
from app.media import detect_media_type

def test_image_video_audio_and_unknown():
    assert detect_media_type("a.JPG") == "image"
    assert detect_media_type("clip.mp4") == "video"
    assert detect_media_type("voice.wav") == "audio"
    assert detect_media_type("notes.txt") is None
    assert detect_media_type("noext") is None
```

- [ ] **Step 2: Run it, verify it fails**

Run: `.venv/Scripts/python -m pytest tests/test_media.py -v`
Expected: FAIL, `ModuleNotFoundError: app.media`.

- [ ] **Step 3: Implement `app/media.py`**

```python
from pathlib import Path

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VIDEO_EXT = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}
AUDIO_EXT = {".wav", ".mp3", ".flac", ".m4a", ".ogg", ".aac"}


def detect_media_type(filename: str) -> str | None:
    ext = Path(filename).suffix.lower()
    if ext in IMAGE_EXT:
        return "image"
    if ext in VIDEO_EXT:
        return "video"
    if ext in AUDIO_EXT:
        return "audio"
    return None
```

- [ ] **Step 4: Run it, verify it passes**

Run: `.venv/Scripts/python -m pytest tests/test_media.py -v` → PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/media.py backend/tests/test_media.py
git commit -m "feat(backend): media-type detection by extension" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

### Task A2: Plugin registry

**Files:**
- Create: `backend/app/registry.py`
- Test: `backend/tests/test_registry.py`, `backend/tests/conftest.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `class Registry(root: Path)` where `root` holds `plugins/` and `registry.json`.
  - `Registry.installed() -> list[dict]` — each `{id, name, media_type, accepts, enabled, is_default}`.
  - `Registry.install_zip(zip_path: Path) -> dict` — validate, unzip, register, return the entry.
  - `Registry.set_enabled(id: str, enabled: bool) -> None`
  - `Registry.set_default(id: str) -> None` — default for that plugin's media_type.
  - `Registry.remove(id: str) -> None`
  - `Registry.default_for(media_type: str) -> dict | None` — enabled default, with `path` and `weights` resolved.
  - Raises `RegistryError(message)` on invalid input.

- [ ] **Step 1: Write `conftest.py` (a helper to build plugin zips)**

`backend/tests/conftest.py`:
```python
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
```

- [ ] **Step 2: Write the failing test**

`backend/tests/test_registry.py`:
```python
import pytest
from app.registry import Registry, RegistryError


def test_install_list_default_enable_remove(tmp_path, make_zip):
    reg = Registry(tmp_path)
    entry = reg.install_zip(make_zip(name="img", media_type="image", accepts=[".png"]))
    assert entry["media_type"] == "image"

    items = reg.installed()
    assert len(items) == 1 and items[0]["enabled"] is True
    # first model for a type becomes its default automatically
    assert items[0]["is_default"] is True
    assert reg.default_for("image")["id"] == entry["id"]

    reg.set_enabled(entry["id"], False)
    assert reg.default_for("image") is None          # disabled can't be default-served

    reg.set_enabled(entry["id"], True)
    reg.remove(entry["id"])
    assert reg.installed() == []
    assert reg.default_for("image") is None


def test_second_model_default_switch(tmp_path, make_zip):
    reg = Registry(tmp_path)
    a = reg.install_zip(make_zip(name="a", media_type="video", accepts=[".mp4"]))
    b = reg.install_zip(make_zip(name="b", media_type="video", accepts=[".mp4"]))
    assert reg.default_for("video")["id"] == a["id"]   # first stays default
    reg.set_default(b["id"])
    assert reg.default_for("video")["id"] == b["id"]


def test_rejects_bad_manifest(tmp_path):
    import zipfile
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("manifest.json", '{"name":"x"}')   # missing media_type etc.
    reg = Registry(tmp_path)
    with pytest.raises(RegistryError):
        reg.install_zip(bad)


def test_rejects_invalid_media_type(tmp_path, make_zip):
    reg = Registry(tmp_path)
    with pytest.raises(RegistryError):
        reg.install_zip(make_zip(media_type="hologram", accepts=[".png"]))
```

- [ ] **Step 3: Run it, verify it fails**

Run: `.venv/Scripts/python -m pytest tests/test_registry.py -v` → FAIL (`app.registry` missing).

- [ ] **Step 4: Implement `app/registry.py`**

```python
from __future__ import annotations

import json
import re
import shutil
import uuid
import zipfile
from pathlib import Path

VALID_TYPES = {"image", "video", "audio"}
REQUIRED_FIELDS = {"name", "media_type", "accepts", "entrypoint", "weights"}


class RegistryError(Exception):
    pass


def _slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "model"


class Registry:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.plugins_dir = self.root / "plugins"
        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        self.state_path = self.root / "registry.json"

    # ---- state ------------------------------------------------------------
    def _load_state(self) -> dict:
        if self.state_path.exists():
            return json.loads(self.state_path.read_text())
        return {"enabled": {}, "default": {}}

    def _save_state(self, state: dict) -> None:
        self.state_path.write_text(json.dumps(state, indent=2))

    def _read_manifest(self, pdir: Path) -> dict:
        mf = pdir / "manifest.json"
        if not mf.exists():
            raise RegistryError("manifest.json missing at zip root")
        try:
            data = json.loads(mf.read_text())
        except json.JSONDecodeError as e:
            raise RegistryError(f"manifest.json is not valid JSON: {e}")
        missing = REQUIRED_FIELDS - data.keys()
        if missing:
            raise RegistryError(f"manifest missing fields: {sorted(missing)}")
        if data["media_type"] not in VALID_TYPES:
            raise RegistryError(f"media_type must be one of {sorted(VALID_TYPES)}")
        return data

    # ---- query ------------------------------------------------------------
    def _manifest_of(self, pid: str) -> dict | None:
        pdir = self.plugins_dir / pid
        if not (pdir / "manifest.json").exists():
            return None
        return json.loads((pdir / "manifest.json").read_text())

    def installed(self) -> list[dict]:
        state = self._load_state()
        out = []
        for pdir in sorted(self.plugins_dir.iterdir()):
            if not pdir.is_dir():
                continue
            m = self._manifest_of(pdir.name)
            if not m:
                continue
            out.append({
                "id": pdir.name,
                "name": m["name"],
                "media_type": m["media_type"],
                "accepts": m.get("accepts", []),
                "enabled": state["enabled"].get(pdir.name, True),
                "is_default": state["default"].get(m["media_type"]) == pdir.name,
            })
        return out

    def default_for(self, media_type: str) -> dict | None:
        state = self._load_state()
        pid = state["default"].get(media_type)
        if not pid or not state["enabled"].get(pid, True):
            return None
        m = self._manifest_of(pid)
        if not m:
            return None
        pdir = self.plugins_dir / pid
        return {"id": pid, "name": m["name"], "media_type": m["media_type"],
                "path": pdir, "weights": pdir / m["weights"],
                "entrypoint": m["entrypoint"]}

    # ---- mutate -----------------------------------------------------------
    def install_zip(self, zip_path: Path) -> dict:
        tmp = self.plugins_dir / f".staging-{uuid.uuid4().hex}"
        try:
            with zipfile.ZipFile(zip_path) as z:
                z.extractall(tmp)
            m = self._read_manifest(tmp)
            if not (tmp / m["weights"]).exists():
                raise RegistryError(f"weights file '{m['weights']}' not in package")
            entry_file = m["entrypoint"].split(":")[0]
            if not (tmp / entry_file).exists():
                raise RegistryError(f"entrypoint file '{entry_file}' not in package")
            pid = _slug(m["name"])
            if (self.plugins_dir / pid).exists():
                pid = f"{pid}-{uuid.uuid4().hex[:6]}"
            tmp.rename(self.plugins_dir / pid)
        except RegistryError:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
        except Exception as e:
            shutil.rmtree(tmp, ignore_errors=True)
            raise RegistryError(f"could not install package: {e}")

        state = self._load_state()
        state["enabled"][pid] = True
        state["default"].setdefault(m["media_type"], pid)   # first of its type = default
        self._save_state(state)
        return {"id": pid, "name": m["name"], "media_type": m["media_type"]}

    def set_enabled(self, pid: str, enabled: bool) -> None:
        if not (self.plugins_dir / pid).is_dir():
            raise RegistryError(f"no such model: {pid}")
        state = self._load_state()
        state["enabled"][pid] = enabled
        self._save_state(state)

    def set_default(self, pid: str) -> None:
        m = self._manifest_of(pid)
        if not m:
            raise RegistryError(f"no such model: {pid}")
        state = self._load_state()
        state["default"][m["media_type"]] = pid
        self._save_state(state)

    def remove(self, pid: str) -> None:
        pdir = self.plugins_dir / pid
        if not pdir.is_dir():
            raise RegistryError(f"no such model: {pid}")
        m = self._manifest_of(pid)
        shutil.rmtree(pdir, ignore_errors=True)
        state = self._load_state()
        state["enabled"].pop(pid, None)
        if m and state["default"].get(m["media_type"]) == pid:
            state["default"].pop(m["media_type"], None)
        self._save_state(state)
```

- [ ] **Step 5: Run it, verify it passes**

Run: `.venv/Scripts/python -m pytest tests/test_registry.py -v` → PASS (all 4).

- [ ] **Step 6: Commit**

```bash
git add backend/app/registry.py backend/tests/test_registry.py backend/tests/conftest.py
git commit -m "feat(backend): plugin registry (install/list/default/enable/remove)" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

### Task A3: Subprocess plugin runner

**Files:**
- Create: `backend/app/run_plugin.py` (subprocess entry), `backend/app/runner.py` (spawner)
- Test: `backend/tests/test_runner.py`

**Interfaces:**
- Consumes: a plugin dir laid out by `Registry` (has `manifest.json`, handler file, weights).
- Produces:
  - `run_plugin(plugin_dir: Path, input_path: Path, extra_env: dict | None = None) -> dict` in `runner.py`. Returns the handler's result dict. Raises `PluginRunError(message, stderr_tail)` on failure or malformed output.
  - `class PluginRunError(Exception)` with `.stderr_tail: str`.

- [ ] **Step 1: Write the failing test**

`backend/tests/test_runner.py`:
```python
import json, zipfile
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
```

- [ ] **Step 2: Run it, verify it fails**

Run: `.venv/Scripts/python -m pytest tests/test_runner.py -v` → FAIL (`app.runner` missing).

- [ ] **Step 3: Implement `app/run_plugin.py` (the subprocess entry)**

```python
"""Subprocess entry. Usage: python -m app.run_plugin <plugin_dir> <input_file>
Prints the handler result dict as JSON on stdout. All logs go to stderr."""
import importlib.util
import json
import sys
from pathlib import Path


def _load_predict(plugin_dir: Path):
    manifest = json.loads((plugin_dir / "manifest.json").read_text())
    entry_file, func = manifest["entrypoint"].split(":")
    spec = importlib.util.spec_from_file_location("plugin_handler",
                                                  plugin_dir / entry_file)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(plugin_dir))
    spec.loader.exec_module(mod)
    return getattr(mod, func), plugin_dir / manifest["weights"]


def main() -> int:
    plugin_dir = Path(sys.argv[1])
    input_file = Path(sys.argv[2])
    predict, weights = _load_predict(plugin_dir)
    result = predict(str(input_file), str(weights))
    sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Implement `app/runner.py` (the spawner + validation)**

```python
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

VALID_DECISIONS = {"FAKE", "REAL", "UNCERTAIN"}


class PluginRunError(Exception):
    def __init__(self, message: str, stderr_tail: str = ""):
        super().__init__(message)
        self.stderr_tail = stderr_tail


def _validate(result) -> dict:
    if not isinstance(result, dict):
        raise PluginRunError("handler did not return a dict")
    if result.get("decision") not in VALID_DECISIONS:
        raise PluginRunError(f"invalid decision: {result.get('decision')!r}")
    score = result.get("score")
    if not isinstance(score, (int, float)) or not (0.0 <= float(score) <= 1.0):
        raise PluginRunError(f"invalid score: {score!r}")
    if not isinstance(result.get("explanation"), str):
        raise PluginRunError("explanation must be a string")
    result.setdefault("details", {})
    return result


def run_plugin(plugin_dir: Path, input_path: Path,
               extra_env: dict | None = None, timeout: int = 600) -> dict:
    backend_root = Path(__file__).resolve().parents[1]   # ROOT/backend
    env = os.environ.copy()
    env["PYTHONPATH"] = str(backend_root) + os.pathsep + env.get("PYTHONPATH", "")
    if extra_env:
        env.update({k: str(v) for k, v in extra_env.items()})
    proc = subprocess.run(
        [sys.executable, "-m", "app.run_plugin", str(plugin_dir), str(input_path)],
        cwd=str(backend_root), env=env, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        tail = (proc.stderr or "").strip()[-2000:]
        raise PluginRunError("plugin failed", tail)
    try:
        result = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise PluginRunError("plugin produced no valid JSON",
                             (proc.stdout or "")[-2000:])
    return _validate(result)
```

- [ ] **Step 5: Run it, verify it passes**

Run: `.venv/Scripts/python -m pytest tests/test_runner.py -v` → PASS (3).

- [ ] **Step 6: Commit**

```bash
git add backend/app/run_plugin.py backend/app/runner.py backend/tests/test_runner.py
git commit -m "feat(backend): subprocess plugin runner with result validation" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

### Task A4: Analyze orchestration

**Files:**
- Create: `backend/app/analyze.py`, `backend/app/config.py`
- Test: `backend/tests/test_analyze.py`

**Interfaces:**
- Consumes: `detect_media_type` (A1), `Registry` (A2), `run_plugin`/`PluginRunError` (A3).
- Produces:
  - `app/config.py`: `Settings` with `.plugins_root: Path`, `.admin_password: str`, `.plugin_env() -> dict` (the `FSVNET_SRC`/`FSVNET_CHECKPOINTS` passthrough); and a module-level `settings` instance.
  - `analyze_file(path: Path, filename: str, registry: Registry, plugin_env: dict | None = None) -> dict` returning either a success dict `{media_type, model, decision, score, explanation, details}` or an error dict `{error, ...}` where `error` ∈ `{unsupported_type, no_model, model_failed}`.

- [ ] **Step 1: Write the failing test**

`backend/tests/test_analyze.py`:
```python
from pathlib import Path
from app.registry import Registry
from app.analyze import analyze_file


def test_unsupported_type(tmp_path):
    reg = Registry(tmp_path / "reg")
    r = analyze_file(tmp_path / "f.txt", "f.txt", reg)
    assert r["error"] == "unsupported_type"


def test_no_model_for_type(tmp_path, make_zip):
    reg = Registry(tmp_path / "reg")
    reg.install_zip(make_zip(name="img", media_type="image", accepts=[".png"]))
    r = analyze_file(tmp_path / "v.mp4", "v.mp4", reg)     # no video model
    assert r["error"] == "no_model" and r["media_type"] == "video"


def test_routes_and_returns_verdict(tmp_path, make_zip):
    reg = Registry(tmp_path / "reg")
    reg.install_zip(make_zip(
        name="img", media_type="image", accepts=[".png"],
        handler_src="def predict(fp, wp):\n"
                    "    return {'decision':'FAKE','score':0.8,'explanation':'e','details':{}}\n"))
    f = tmp_path / "x.png"; f.write_bytes(b"\x89PNG")
    r = analyze_file(f, "x.png", reg)
    assert r["decision"] == "FAKE" and r["model"] == "img" and r["media_type"] == "image"


def test_model_failure_surfaced(tmp_path, make_zip):
    reg = Registry(tmp_path / "reg")
    reg.install_zip(make_zip(
        name="img", media_type="image", accepts=[".png"],
        handler_src="def predict(fp, wp):\n    raise RuntimeError('kaboom')\n"))
    f = tmp_path / "x.png"; f.write_bytes(b"\x89PNG")
    r = analyze_file(f, "x.png", reg)
    assert r["error"] == "model_failed" and "kaboom" in r["message"]
```

- [ ] **Step 2: Run it, verify it fails**

Run: `.venv/Scripts/python -m pytest tests/test_analyze.py -v` → FAIL.

- [ ] **Step 3: Implement `app/config.py`**

```python
import os
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]


class Settings:
    def __init__(self):
        self.plugins_root = BACKEND_ROOT / "models"
        self.admin_password = os.environ.get("ADMIN_PASSWORD", "changeme")
        self._fsvnet_src = os.environ.get("FSVNET_SRC", "")
        self._fsvnet_ckpts = os.environ.get("FSVNET_CHECKPOINTS", "")

    def plugin_env(self) -> dict:
        env = {}
        if self._fsvnet_src:
            env["FSVNET_SRC"] = str((BACKEND_ROOT / self._fsvnet_src).resolve())
        if self._fsvnet_ckpts:
            env["FSVNET_CHECKPOINTS"] = str((BACKEND_ROOT / self._fsvnet_ckpts).resolve())
        return env


settings = Settings()
```

- [ ] **Step 4: Implement `app/analyze.py`**

```python
from pathlib import Path

from .media import detect_media_type
from .registry import Registry
from .runner import run_plugin, PluginRunError


def analyze_file(path: Path, filename: str, registry: Registry,
                 plugin_env: dict | None = None) -> dict:
    media_type = detect_media_type(filename)
    if media_type is None:
        return {"error": "unsupported_type", "filename": filename,
                "message": "This file type is not supported (image, video or audio only)."}

    plugin = registry.default_for(media_type)
    if plugin is None:
        return {"error": "no_model", "media_type": media_type,
                "message": f"No {media_type} model is installed."}

    try:
        result = run_plugin(plugin["path"], path, extra_env=plugin_env)
    except PluginRunError as e:
        return {"error": "model_failed", "model": plugin["name"],
                "message": str(e) + (f": {e.stderr_tail}" if e.stderr_tail else ""),
                "stderr_tail": e.stderr_tail}

    return {"media_type": media_type, "model": plugin["name"], **result}
```

- [ ] **Step 5: Run it, verify it passes**

Run: `.venv/Scripts/python -m pytest tests/test_analyze.py -v` → PASS (4).

- [ ] **Step 6: Commit**

```bash
git add backend/app/analyze.py backend/app/config.py backend/tests/test_analyze.py
git commit -m "feat(backend): analyze orchestration (route, run, honest errors)" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

### Task A5: FastAPI routes

**Files:**
- Create: `backend/app/main.py`
- Test: `backend/tests/test_api.py`

**Interfaces:**
- Consumes: `analyze_file` (A4), `Registry` (A2), `settings` (A4).
- Produces: a FastAPI `app` with routes from the spec. The registry root and admin password are read from `settings`, overridable in tests via env + app state.

- [ ] **Step 1: Write the failing test**

`backend/tests/test_api.py`:
```python
import os
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "secret")
    # point the registry at a temp dir before importing the app
    import app.config as config
    config.settings.plugins_root = tmp_path
    config.settings.admin_password = "secret"
    import importlib
    import app.main as main
    importlib.reload(main)
    return TestClient(main.app)


def test_models_empty_then_install_and_route(client, make_zip):
    assert client.get("/api/models").json() == []

    zpath = make_zip(name="img", media_type="image", accepts=[".png"],
                     handler_src="def predict(fp, wp):\n"
                                 "    return {'decision':'REAL','score':0.3,"
                                 "'explanation':'e','details':{}}\n")
    # upload requires admin header
    with open(zpath, "rb") as f:
        r = client.post("/api/models", files={"file": ("img.zip", f, "application/zip")})
    assert r.status_code == 401
    with open(zpath, "rb") as f:
        r = client.post("/api/models", files={"file": ("img.zip", f, "application/zip")},
                        headers={"X-Admin-Password": "secret"})
    assert r.status_code == 200
    assert len(client.get("/api/models").json()) == 1

    # analyze routes to it
    r = client.post("/api/analyze", files={"file": ("a.png", b"\x89PNG", "image/png")})
    body = r.json()
    assert r.status_code == 200 and body["decision"] == "REAL"


def test_analyze_no_model(client):
    r = client.post("/api/analyze", files={"file": ("a.mp4", b"\x00", "video/mp4")})
    assert r.status_code == 422 and r.json()["error"] == "no_model"
```

- [ ] **Step 2: Run it, verify it fails**

Run: `.venv/Scripts/python -m pytest tests/test_api.py -v` → FAIL.

- [ ] **Step 3: Implement `app/main.py`**

```python
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .analyze import analyze_file
from .config import settings
from .registry import Registry, RegistryError

app = FastAPI(title="Media Authenticity Verification")
app.add_middleware(
    CORSMiddleware, allow_origins=["http://localhost:3000"],
    allow_methods=["*"], allow_headers=["*"])

ERROR_STATUS = {"unsupported_type": 415, "no_model": 422, "model_failed": 500}


def registry() -> Registry:
    return Registry(settings.plugins_root)


def require_admin(x_admin_password: str | None):
    if x_admin_password != settings.admin_password:
        raise HTTPException(status_code=401, detail="admin password required")


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)):
    suffix = Path(file.filename or "").suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = Path(tmp.name)
    try:
        result = analyze_file(tmp_path, file.filename or "", registry(),
                              plugin_env=settings.plugin_env())
    finally:
        tmp_path.unlink(missing_ok=True)
    status = ERROR_STATUS.get(result.get("error"), 200)
    return JSONResponse(result, status_code=status)


@app.get("/api/models")
def list_models():
    return registry().installed()


@app.post("/api/models")
async def install_model(file: UploadFile = File(...),
                        x_admin_password: str | None = Header(default=None)):
    require_admin(x_admin_password)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
        tmp.write(await file.read())
        zpath = Path(tmp.name)
    try:
        entry = registry().install_zip(zpath)
    except RegistryError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        zpath.unlink(missing_ok=True)
    return entry


class ModelPatch(BaseModel):
    enabled: bool | None = None
    make_default: bool | None = None


@app.patch("/api/models/{model_id}")
def patch_model(model_id: str, body: ModelPatch,
                x_admin_password: str | None = Header(default=None)):
    require_admin(x_admin_password)
    reg = registry()
    try:
        if body.enabled is not None:
            reg.set_enabled(model_id, body.enabled)
        if body.make_default:
            reg.set_default(model_id)
    except RegistryError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"ok": True}


@app.delete("/api/models/{model_id}")
def delete_model(model_id: str, x_admin_password: str | None = Header(default=None)):
    require_admin(x_admin_password)
    try:
        registry().remove(model_id)
    except RegistryError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"ok": True}
```

- [ ] **Step 4: Run it, verify it passes**

Run: `.venv/Scripts/python -m pytest tests/test_api.py -v` → PASS (2). Then run the whole suite: `.venv/Scripts/python -m pytest -v` → all green.

- [ ] **Step 5: Commit**

```bash
git add backend/app/main.py backend/tests/test_api.py
git commit -m "feat(backend): FastAPI routes for analyze + model admin" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Phase B — Plugin template + shipped plugins

### Task B1: Plugin author template

**Files:**
- Create: `backend/plugin_template/manifest.json`, `backend/plugin_template/handler.py`
- Test: `backend/tests/test_template.py`

**Interfaces:**
- Produces: a scaffold matching `docs/MODEL_PACKAGING_GUIDE.md`. The test asserts the template is a *valid* package (installs cleanly), so the scaffold can't rot.

- [ ] **Step 1: Write the failing test**

`backend/tests/test_template.py`:
```python
import shutil, zipfile
from pathlib import Path
from app.registry import Registry

TEMPLATE = Path(__file__).resolve().parents[1] / "plugin_template"


def test_template_is_a_valid_package(tmp_path):
    # the template ships no real weights; add a stub so it validates
    stage = tmp_path / "pkg"; shutil.copytree(TEMPLATE, stage)
    (stage / "weights.bin").write_bytes(b"\x00")
    z = tmp_path / "t.zip"
    with zipfile.ZipFile(z, "w") as zf:
        for p in stage.iterdir():
            zf.write(p, p.name)
    reg = Registry(tmp_path / "reg")
    entry = reg.install_zip(z)
    assert entry["media_type"] in {"image", "video", "audio"}
```

- [ ] **Step 2: Run it, verify it fails**

Run: `.venv/Scripts/python -m pytest tests/test_template.py -v` → FAIL (no template dir).

- [ ] **Step 3: Write the template files**

`backend/plugin_template/manifest.json`:
```json
{
  "name": "My Model (rename me)",
  "version": "1.0",
  "media_type": "image",
  "accepts": [".jpg", ".jpeg", ".png", ".webp"],
  "entrypoint": "handler.py:predict",
  "weights": "weights.bin",
  "requirements": []
}
```

`backend/plugin_template/handler.py`:
```python
"""Plugin handler template. See docs/MODEL_PACKAGING_GUIDE.md for the full contract.

Rules: load weights from `weights_path`; do ALL preprocessing here; never print to
stdout (use stderr); no network; on failure raise (never return a fake verdict);
return the exact dict below. Cast numbers to Python float/int.
"""


def predict(file_path: str, weights_path: str) -> dict:
    # 1) load your model architecture and the weights at weights_path
    # 2) preprocess the file at file_path exactly as in training
    # 3) run inference, get a fake-probability p (0..1)
    p = 0.5  # <-- replace with real inference

    if p < 0.45:
        decision, score = "REAL", 1.0 - p
    elif p > 0.55:
        decision, score = "FAKE", p
    else:
        decision, score = "UNCERTAIN", 1.0 - abs(p - 0.5) * 2

    return {
        "decision": decision,
        "score": round(float(score), 4),
        "explanation": f"Replace this with a grounded explanation. p(fake)={p:.2f}.",
        "details": {},
    }
```

- [ ] **Step 4: Run it, verify it passes**

Run: `.venv/Scripts/python -m pytest tests/test_template.py -v` → PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/plugin_template backend/tests/test_template.py
git commit -m "feat(backend): plugin author template matching the packaging guide" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

### Task B2: Shipped FSV-Net video plugin + build/install script

**Files:**
- Create: `backend/plugins_src/fsvnet_video/manifest.json`, `backend/plugins_src/fsvnet_video/handler.py`
- Create: `backend/scripts/install_builtin.py`
- Test: `backend/tests/test_fsvnet_handler.py` (marked slow; skips if torch/repo absent)

**Interfaces:**
- Consumes: the repo's `fsvnet` package via `FSVNET_SRC` env (injected by the runner from `settings.plugin_env()`).
- Produces: a working `video` plugin. `install_builtin.py` copies the `C1` checkpoint in as `weights.pt`, zips the package, and installs it via `Registry.install_zip`.

Reference implementation to mirror: `Deepfake-Detection/streamlit/app.py` functions `read_frames` (L243), `crop_faces` (L287), `_load_model` (L539), `run_models` (L556). The handler condenses those for a single landmark-free checkpoint.

- [ ] **Step 1: Write the handler**

`backend/plugins_src/fsvnet_video/handler.py`:
```python
"""FSV-Net face-swap video detector, wrapped as a plugin.

Reuses the project's `fsvnet` package, found via the FSVNET_SRC env var that the
app's runner injects. Landmark-free: uses a checkpoint whose LMF branch is off
(B0 or C1), because an arbitrary upload carries no 81-point landmarks.
"""
import os
import sys

import numpy as np

N_FRAMES = 16
UNCERTAIN_LO, UNCERTAIN_HI = 0.45, 0.55


def _ensure_fsvnet_on_path():
    src = os.environ.get("FSVNET_SRC")
    if not src:
        raise RuntimeError("FSVNET_SRC is not set; cannot import the fsvnet package")
    if src not in sys.path:
        sys.path.insert(0, src)


def _read_frames(path, want):
    import cv2
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise RuntimeError("video could not be decoded (codec/corruption)")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    frames = []
    idxs = (np.unique(np.linspace(0, total - 1, min(want, total)).astype(int))
            if total > 0 else range(want))
    for i in idxs:
        if total > 0:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, fr = cap.read()
        if not ok:
            continue
        frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
    cap.release()
    if not frames:
        raise RuntimeError("no frames could be decoded")
    return np.stack(frames)


def predict(file_path: str, weights_path: str) -> dict:
    _ensure_fsvnet_on_path()
    import cv2
    import torch
    from fsvnet import Config
    from fsvnet.model import build_model
    from fsvnet.dataset_frames import normalise
    from fsvnet.faces import build_detector, crop_clip

    frames = _read_frames(file_path, N_FRAMES)
    det = build_detector("auto")
    cropped = crop_clip(frames, det, img_size=256, margin=0.30, detect_every=8)
    face_ratio = float(cropped.face_ratio)

    blob = torch.load(weights_path, map_location="cpu", weights_only=False)
    use_tsc = bool(blob.get("use_tsc", False))
    cfg = Config()
    cfg.data.num_frames, cfg.data.img_size = len(cropped.frames), 224
    cfg.model.use_tsc, cfg.model.use_lmf = use_tsc, False
    cfg.model.pretrained = False
    model = build_model(cfg)
    sd = blob["state_dict"] if "state_dict" in blob else blob
    model.load_state_dict(sd, strict=False)
    model.eval()

    small = np.stack([cv2.resize(f, (224, 224), interpolation=cv2.INTER_AREA)
                      for f in cropped.frames])
    clip = normalise(small)[None]
    with torch.no_grad():
        p_fake = float(model.predict_proba(clip, lmf=None)[0, 1])

    if p_fake < UNCERTAIN_LO:
        decision, score = "REAL", 1.0 - p_fake
    elif p_fake > UNCERTAIN_HI:
        decision, score = "FAKE", p_fake
    else:
        decision, score = "UNCERTAIN", 1.0 - abs(p_fake - 0.5) * 2

    channels = "spatial + frequency + SRM" + (" + temporal coherence (TSC)" if use_tsc else "")
    caveat = ("" if face_ratio >= 0.6 else
              f" A face was found in only {face_ratio*100:.0f}% of sampled frames, "
              "so treat this as unreliable.")
    explanation = (
        f"FSV-Net analysed {len(cropped.frames)} sampled frames using {channels}. "
        f"Estimated probability of face-swap manipulation: {p_fake:.2f}. "
        f"Verdict: {decision} (certainty {score:.2f}).{caveat} "
        "Trained on Celeb-DF-v2 face swaps; treat other manipulation types as untested."
    )
    return {
        "decision": decision,
        "score": round(float(score), 4),
        "explanation": explanation,
        "details": {"p_fake": round(p_fake, 4), "face_ratio": round(face_ratio, 3),
                    "use_tsc": use_tsc, "frames": len(cropped.frames)},
    }
```

- [ ] **Step 2: Write the manifest**

`backend/plugins_src/fsvnet_video/manifest.json`:
```json
{
  "name": "FSV-Net — face-swap video",
  "version": "1.0",
  "media_type": "video",
  "accepts": [".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"],
  "entrypoint": "handler.py:predict",
  "weights": "weights.pt",
  "requirements": []
}
```

- [ ] **Step 3: Write the build/install script**

`backend/scripts/install_builtin.py`:
```python
"""Build and install the shipped plugin(s): copy the checkpoint in as the
weights file, zip the package, and install it through the Registry."""
import os
import shutil
import sys
import zipfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app.config import settings           # noqa: E402
from app.registry import Registry         # noqa: E402

CKPTS = Path(os.environ.get("FSVNET_CHECKPOINTS",
             BACKEND / ".." / "Deepfake-Detection" / "models" / "checkpoints")).resolve()


def build_and_install(src_name: str, checkpoint: str):
    src = BACKEND / "plugins_src" / src_name
    ckpt = CKPTS / checkpoint
    if not ckpt.exists():
        print(f"SKIP {src_name}: checkpoint {ckpt} not found")
        return
    staging = BACKEND / "models" / f".build-{src_name}"
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(src, staging)
    shutil.copy(ckpt, staging / "weights.pt")
    zpath = BACKEND / "models" / f"{src_name}.zip"
    with zipfile.ZipFile(zpath, "w") as z:
        for p in staging.iterdir():
            z.write(p, p.name)
    shutil.rmtree(staging)
    entry = Registry(settings.plugins_root).install_zip(zpath)
    zpath.unlink(missing_ok=True)
    print(f"installed {entry['id']} ({entry['media_type']})")


if __name__ == "__main__":
    build_and_install("fsvnet_video", "fsvnet_dfe_C1.pt")
```

- [ ] **Step 4: Write a self-check test (skips without torch/repo/clip)**

`backend/tests/test_fsvnet_handler.py`:
```python
import os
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
```

- [ ] **Step 5: Run the self-check (needs the repo's torch env on PATH)**

Run: `.venv/Scripts/python -m pytest tests/test_fsvnet_handler.py -v`
Expected: PASS if torch/opencv are importable in this interpreter; otherwise SKIPPED. If SKIPPED because torch isn't in `.venv`, run it once with the repo's interpreter that has torch, or `pip install torch torchvision opencv-python` into `.venv`. Record the actual outcome (PASS or SKIP) — do not claim PASS if it skipped.

- [ ] **Step 6: Commit**

```bash
git add backend/plugins_src backend/scripts/install_builtin.py backend/tests/test_fsvnet_handler.py
git commit -m "feat(backend): shipped FSV-Net video plugin + install script" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

### Task B3 (conditional): Image plugin from `image_stage`

**Files:**
- Create: `backend/plugins_src/fsvnet_image/manifest.json`, `backend/plugins_src/fsvnet_image/handler.py`

**Interfaces:**
- Produces: an `image` plugin wrapping `Deepfake-Detection/image_stage/src/inference_pipeline.py`.

**Precondition check first.** Run:
```bash
ls "C:/Users/taham/Documents/College/captstone/mainUI1/Deepfake-Detection/image_stage/src"
```
Read `image_stage/src/inference_pipeline.py` and `image_stage/README.md` to find (a) the model class, (b) where its weights are, (c) the preprocessing. **If no usable image weights exist, STOP and report that image ships framework-ready only** (the registry already returns `no_model` honestly) — do not fabricate a handler. If weights exist:

- [ ] **Step 1:** Write `handler.py` following the Task B1 template and the image example in `docs/MODEL_PACKAGING_GUIDE.md` §4, using the real `inference_pipeline` call and preprocessing. Map its output to `{decision, score, explanation, details}`.
- [ ] **Step 2:** Write `manifest.json` with `media_type: "image"`, `accepts` image extensions, `weights` naming the shipped file.
- [ ] **Step 3:** Add a branch to `scripts/install_builtin.py` `__main__` to build/install it (copying its real weights).
- [ ] **Step 4:** Add a skip-guarded self-check test mirroring Task B2 Step 4 against an image in `Deepfake-Detection/seedance_segments/*.jpg`.
- [ ] **Step 5: Commit**
```bash
git add backend/plugins_src/fsvnet_image backend/scripts/install_builtin.py backend/tests/test_image_handler.py
git commit -m "feat(backend): image plugin from image_stage" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Phase C — Frontend (Next.js)

Frontend tasks verify by `npm run build` (catches type errors) plus a manual browser check against a running backend. No JS test framework (demo scope).

### Task C1: Scaffold Next.js + Tailwind + shell (Header/Footer)

**Files:**
- Create: the `frontend/` app via `create-next-app`
- Create/replace: `frontend/app/layout.tsx`, `frontend/app/globals.css`
- Create: `frontend/components/Header.tsx`, `frontend/components/Footer.tsx`
- Create: `frontend/public/pesu.png`, `frontend/public/pesu-isfcr.png` (placeholders), `frontend/.env.local`

**Interfaces:**
- Produces: a running Next.js app whose every page shows the branded header + footer. Backend base URL read from `NEXT_PUBLIC_API_BASE`.

- [ ] **Step 1: Scaffold**

```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1"
npx create-next-app@latest frontend --typescript --tailwind --app --eslint --src-dir=false --import-alias "@/*" --no-turbopack
```

- [ ] **Step 2: Env + placeholder logos**

`frontend/.env.local`:
```
NEXT_PUBLIC_API_BASE=http://localhost:8000
```
Put any two small PNGs at `frontend/public/pesu.png` and `frontend/public/pesu-isfcr.png` as placeholders (Taha replaces them with the real logos later). A 1×1 transparent PNG is fine as a stand-in.

- [ ] **Step 3: Header**

`frontend/components/Header.tsx`:
```tsx
import Image from "next/image";

export default function Header() {
  return (
    <header className="w-full border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-6 py-4">
        <Image src="/pesu.png" alt="PES University" width={64} height={64}
               className="h-12 w-auto object-contain" />
        <h1 className="text-center text-xl font-semibold tracking-tight text-slate-800 sm:text-2xl">
          Media Authenticity Verification
        </h1>
        <Image src="/pesu-isfcr.png" alt="PESU ISFCR" width={64} height={64}
               className="h-12 w-auto object-contain" />
      </div>
    </header>
  );
}
```

- [ ] **Step 4: Footer**

`frontend/components/Footer.tsx`:
```tsx
export default function Footer() {
  return (
    <footer className="mt-auto w-full border-t border-slate-200 bg-white py-4">
      <p className="text-center text-sm text-slate-500">
        © {new Date().getFullYear()} PESU-ISFCR. All rights reserved.
      </p>
    </footer>
  );
}
```

- [ ] **Step 5: Layout wires them in**

Replace `frontend/app/layout.tsx` body with a flex column so the footer sticks to the bottom:
```tsx
import type { Metadata } from "next";
import "./globals.css";
import Header from "@/components/Header";
import Footer from "@/components/Footer";

export const metadata: Metadata = {
  title: "Media Authenticity Verification",
  description: "Upload media; get a deepfake verdict, certainty, and explanation.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
        <Header />
        <main className="mx-auto w-full max-w-5xl flex-1 px-6 py-8">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
```

- [ ] **Step 6: Verify the build**

Run:
```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1/frontend"
npm run build
```
Expected: build succeeds with no type errors.

- [ ] **Step 7: Commit**

```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1"
git add frontend
git commit -m "feat(frontend): next.js scaffold with branded header and footer" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

### Task C2: API lib + main page (upload → analyze → result)

**Files:**
- Create: `frontend/lib/api.ts`, `frontend/components/UploadZone.tsx`, `frontend/components/ResultCard.tsx`
- Replace: `frontend/app/page.tsx`

**Interfaces:**
- Consumes: backend `POST /api/analyze`.
- Produces:
  - `lib/api.ts`: `analyze(file: File): Promise<AnalyzeResult>` and the `AnalyzeResult` type (success | error union).
  - `UploadZone({ onPick }: { onPick: (f: File) => void })`.
  - `ResultCard({ result }: { result: AnalyzeSuccess })`.

- [ ] **Step 1: `lib/api.ts`**

```ts
export const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export type AnalyzeSuccess = {
  media_type: string; model: string; decision: "FAKE" | "REAL" | "UNCERTAIN";
  score: number; explanation: string; details?: Record<string, unknown>;
};
export type AnalyzeError = { error: string; message: string; media_type?: string };
export type AnalyzeResult = AnalyzeSuccess | AnalyzeError;

export function isError(r: AnalyzeResult): r is AnalyzeError {
  return (r as AnalyzeError).error !== undefined;
}

export async function analyze(file: File): Promise<AnalyzeResult> {
  const fd = new FormData();
  fd.append("file", file);
  const res = await fetch(`${API_BASE}/api/analyze`, { method: "POST", body: fd });
  return res.json();
}
```

- [ ] **Step 2: `components/UploadZone.tsx`**

```tsx
"use client";
import { useRef, useState } from "react";

export default function UploadZone({ onPick }: { onPick: (f: File) => void }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [name, setName] = useState<string>("");

  function handle(f?: File | null) {
    if (!f) return;
    setName(f.name);
    onPick(f);
  }

  return (
    <div
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => { e.preventDefault(); handle(e.dataTransfer.files?.[0]); }}
      onClick={() => inputRef.current?.click()}
      className="cursor-pointer rounded-xl border-2 border-dashed border-slate-300 bg-white
                 px-6 py-12 text-center transition hover:border-slate-400"
    >
      <p className="text-slate-600">
        {name ? `Selected: ${name}` : "Drag a file here, or click to choose"}
      </p>
      <p className="mt-1 text-xs text-slate-400">Image, video, or audio</p>
      <input ref={inputRef} type="file" hidden
             accept="image/*,video/*,audio/*"
             onChange={(e) => handle(e.target.files?.[0])} />
    </div>
  );
}
```

- [ ] **Step 3: `components/ResultCard.tsx`**

```tsx
import type { AnalyzeSuccess } from "@/lib/api";

const COLOR: Record<string, string> = {
  FAKE: "border-red-500 bg-red-50 text-red-700",
  REAL: "border-emerald-600 bg-emerald-50 text-emerald-700",
  UNCERTAIN: "border-amber-500 bg-amber-50 text-amber-700",
};

export default function ResultCard({ result }: { result: AnalyzeSuccess }) {
  const pct = Math.round(result.score * 100);
  return (
    <div id="result-card" className="space-y-5 rounded-xl border border-slate-200 bg-white p-6">
      <div className={`rounded-lg border-l-4 px-4 py-3 ${COLOR[result.decision]}`}>
        <div className="text-2xl font-bold">{result.decision}</div>
        <div className="text-sm opacity-80">
          {result.media_type} · {result.model}
        </div>
      </div>

      <div>
        <div className="mb-1 flex justify-between text-sm text-slate-600">
          <span>Certainty</span><span>{pct}%</span>
        </div>
        <div className="h-2 w-full overflow-hidden rounded bg-slate-100">
          <div className="h-full bg-slate-700" style={{ width: `${pct}%` }} />
        </div>
      </div>

      <div>
        <h3 className="mb-1 text-sm font-semibold text-slate-700">Explanation</h3>
        <p className="text-sm leading-relaxed text-slate-600">{result.explanation}</p>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: `app/page.tsx`**

```tsx
"use client";
import { useState } from "react";
import UploadZone from "@/components/UploadZone";
import ResultCard from "@/components/ResultCard";
import { analyze, isError, type AnalyzeResult } from "@/lib/api";

export default function Home() {
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<AnalyzeResult | null>(null);

  async function onPick(file: File) {
    setBusy(true); setResult(null);
    try {
      setResult(await analyze(file));
    } catch {
      setResult({ error: "network", message: "Could not reach the analysis server." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <p className="text-center text-slate-600">Please upload your file here.</p>
      <UploadZone onPick={onPick} />
      {busy && <p className="text-center text-slate-500">Running analysis…</p>}
      {result && !busy && (
        isError(result)
          ? <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-amber-800">
              {result.message}
            </div>
          : <ResultCard result={result} />
      )}
    </div>
  );
}
```

- [ ] **Step 5: Verify build + manual run**

```bash
npm run build
```
Then, with the backend running (Phase D) and a video model installed, `npm run dev`, open http://localhost:3000, upload a demo clip, and confirm the ResultCard shows decision + certainty + explanation. Record the result.

- [ ] **Step 6: Commit**

```bash
git add frontend/lib frontend/components/UploadZone.tsx frontend/components/ResultCard.tsx frontend/app/page.tsx
git commit -m "feat(frontend): main page upload-analyze-result flow" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

### Task C3: PDF download

**Files:**
- Create: `frontend/lib/pdf.ts`
- Modify: `frontend/components/ResultCard.tsx` (add a Download PDF button)

**Interfaces:**
- Consumes: `AnalyzeSuccess`.
- Produces: `downloadReportPdf(result: AnalyzeSuccess, fileName: string): void` using jsPDF.

- [ ] **Step 1: Install jsPDF**

```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1/frontend"
npm install jspdf@2.5.2
```

- [ ] **Step 2: `lib/pdf.ts`**

```ts
import { jsPDF } from "jspdf";
import type { AnalyzeSuccess } from "@/lib/api";

export function downloadReportPdf(result: AnalyzeSuccess, fileName: string) {
  const doc = new jsPDF({ unit: "pt", format: "a4" });
  const margin = 48;
  let y = margin;

  doc.setFontSize(18).text("Media Authenticity Verification", margin, y); y += 14;
  doc.setFontSize(10).setTextColor(120)
     .text(`PESU-ISFCR · ${new Date().toLocaleString()}`, margin, y); y += 28;
  doc.setTextColor(0);

  const row = (label: string, value: string) => {
    doc.setFontSize(11).setTextColor(120).text(label, margin, y);
    doc.setFontSize(12).setTextColor(0).text(value, margin + 120, y);
    y += 22;
  };
  row("File", fileName);
  row("Media type", result.media_type);
  row("Model", result.model);
  row("Decision", result.decision);
  row("Certainty", `${Math.round(result.score * 100)}%`);
  y += 8;

  doc.setFontSize(11).setTextColor(120).text("Explanation", margin, y); y += 18;
  doc.setFontSize(11).setTextColor(0);
  for (const line of doc.splitTextToSize(result.explanation, 515 - margin)) {
    doc.text(line, margin, y); y += 16;
  }
  doc.save(`authenticity-report-${fileName}.pdf`);
}
```

- [ ] **Step 3: Add the button to `ResultCard.tsx`**

Make it a client component and add a button. At the top add `"use client";`, import `downloadReportPdf`, accept an optional `fileName` prop, and add after the Explanation block:
```tsx
      <button
        onClick={() => downloadReportPdf(result, fileName ?? "file")}
        className="rounded-lg bg-slate-800 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700"
      >
        Download PDF
      </button>
```
Update the signature to `{ result, fileName }: { result: AnalyzeSuccess; fileName?: string }` and pass `fileName` from `page.tsx` (store the picked file's name in state).

- [ ] **Step 4: Verify build + manual PDF check**

```bash
npm run build
```
Run the app, analyze a file, click **Download PDF**, confirm a readable report downloads. Record the result.

- [ ] **Step 5: Commit**

```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1"
git add frontend/lib/pdf.ts frontend/components/ResultCard.tsx frontend/app/page.tsx frontend/package.json frontend/package-lock.json
git commit -m "feat(frontend): client-side PDF report download" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

### Task C4: Admin panel

**Files:**
- Create: `frontend/components/ModelTable.tsx`, `frontend/app/admin/page.tsx`
- Modify: `frontend/lib/api.ts` (admin calls)

**Interfaces:**
- Consumes: backend `GET/POST/PATCH/DELETE /api/models` (mutations send `X-Admin-Password`).
- Produces: admin fetch helpers in `api.ts`; a password-gated admin page listing models with enable/default/delete and a zip upload form.

- [ ] **Step 1: Extend `lib/api.ts`**

```ts
export type ModelInfo = {
  id: string; name: string; media_type: string;
  accepts: string[]; enabled: boolean; is_default: boolean;
};

export async function listModels(): Promise<ModelInfo[]> {
  const r = await fetch(`${API_BASE}/api/models`);
  return r.json();
}
export async function uploadModel(file: File, pw: string) {
  const fd = new FormData(); fd.append("file", file);
  const r = await fetch(`${API_BASE}/api/models`,
    { method: "POST", body: fd, headers: { "X-Admin-Password": pw } });
  if (!r.ok) throw new Error((await r.json()).detail || "upload failed");
  return r.json();
}
export async function patchModel(id: string, body: { enabled?: boolean; make_default?: boolean }, pw: string) {
  const r = await fetch(`${API_BASE}/api/models/${id}`, {
    method: "PATCH", headers: { "Content-Type": "application/json", "X-Admin-Password": pw },
    body: JSON.stringify(body) });
  if (!r.ok) throw new Error("update failed");
}
export async function deleteModel(id: string, pw: string) {
  const r = await fetch(`${API_BASE}/api/models/${id}`,
    { method: "DELETE", headers: { "X-Admin-Password": pw } });
  if (!r.ok) throw new Error("delete failed");
}
```

- [ ] **Step 2: `components/ModelTable.tsx`**

```tsx
"use client";
import type { ModelInfo } from "@/lib/api";

export default function ModelTable({
  models, onToggle, onDefault, onDelete,
}: {
  models: ModelInfo[];
  onToggle: (m: ModelInfo) => void;
  onDefault: (m: ModelInfo) => void;
  onDelete: (m: ModelInfo) => void;
}) {
  if (!models.length) return <p className="text-slate-500">No models installed yet.</p>;
  return (
    <table className="w-full text-sm">
      <thead className="text-left text-slate-500">
        <tr><th className="py-2">Name</th><th>Type</th><th>Default</th><th>Enabled</th><th></th></tr>
      </thead>
      <tbody>
        {models.map((m) => (
          <tr key={m.id} className="border-t border-slate-100">
            <td className="py-2 font-medium">{m.name}</td>
            <td>{m.media_type}</td>
            <td>
              {m.is_default ? <span className="text-emerald-600">default</span>
                : <button onClick={() => onDefault(m)} className="text-slate-500 underline">make default</button>}
            </td>
            <td><button onClick={() => onToggle(m)} className="underline">{m.enabled ? "disable" : "enable"}</button></td>
            <td><button onClick={() => onDelete(m)} className="text-red-600 underline">delete</button></td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
```

- [ ] **Step 3: `app/admin/page.tsx`**

```tsx
"use client";
import { useEffect, useState } from "react";
import ModelTable from "@/components/ModelTable";
import { listModels, uploadModel, patchModel, deleteModel, type ModelInfo } from "@/lib/api";

export default function Admin() {
  const [pw, setPw] = useState("");
  const [authed, setAuthed] = useState(false);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [msg, setMsg] = useState("");

  async function refresh() { setModels(await listModels()); }
  useEffect(() => { if (authed) refresh(); }, [authed]);

  async function act(fn: () => Promise<unknown>) {
    try { await fn(); await refresh(); setMsg(""); }
    catch (e) { setMsg((e as Error).message); }
  }

  if (!authed) {
    return (
      <div className="mx-auto max-w-sm space-y-3">
        <h2 className="text-lg font-semibold">Admin</h2>
        <input type="password" value={pw} onChange={(e) => setPw(e.target.value)}
               placeholder="Admin password"
               className="w-full rounded border border-slate-300 px-3 py-2" />
        <button onClick={() => setAuthed(true)}
                className="w-full rounded bg-slate-800 px-4 py-2 text-white">Enter</button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h2 className="text-lg font-semibold">Model administration</h2>
      {msg && <p className="text-red-600">{msg}</p>}
      <ModelTable
        models={models}
        onToggle={(m) => act(() => patchModel(m.id, { enabled: !m.enabled }, pw))}
        onDefault={(m) => act(() => patchModel(m.id, { make_default: true }, pw))}
        onDelete={(m) => act(() => deleteModel(m.id, pw))}
      />
      <div className="rounded-lg border border-slate-200 bg-white p-4">
        <h3 className="mb-2 font-medium">Add a model (.zip)</h3>
        <input type="file" accept=".zip"
               onChange={(e) => {
                 const f = e.target.files?.[0];
                 if (f) act(() => uploadModel(f, pw));
               }} />
        <p className="mt-2 text-xs text-slate-500">
          Package format: see docs/MODEL_PACKAGING_GUIDE.md
        </p>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Verify build + manual admin check**

```bash
npm run build
```
Run the app, open http://localhost:3000/admin, enter the password from `backend/.env`, confirm the installed FSV-Net video model lists, toggling/default/delete work, and a zip upload installs. Record the result.

- [ ] **Step 5: Commit**

```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1"
git add frontend/lib/api.ts frontend/components/ModelTable.tsx frontend/app/admin
git commit -m "feat(frontend): admin panel to manage model plugins" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Phase D — Integration & run docs

### Task D1: End-to-end wiring + README

**Files:**
- Create: `ROOT/README.md` (run instructions)
- Create: `ROOT/backend/.env` (from `.env.example`, real values)

**Interfaces:**
- Produces: a documented two-process run and a verified end-to-end path.

- [ ] **Step 1: Create `backend/.env`**

Copy `.env.example` to `.env`; set `ADMIN_PASSWORD` to a real demo value; confirm `FSVNET_SRC`/`FSVNET_CHECKPOINTS` point at the repo. Ensure the interpreter running the backend has torch + opencv (either install into `.venv`, or run uvicorn with the repo's Python that already has them — document whichever is used).

- [ ] **Step 2: Install the shipped video plugin**

```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1/backend"
.venv/Scripts/python scripts/install_builtin.py
```
Expected: `installed fsv-net-face-swap-video (video)`.

- [ ] **Step 3: Start backend**

```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1/backend"
.venv/Scripts/python -m uvicorn app.main:app --port 8000
```

- [ ] **Step 4: Start frontend (new terminal)**

```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1/frontend"
npm run dev
```

- [ ] **Step 5: End-to-end smoke**

In the browser at http://localhost:3000: upload `Deepfake-Detection/demo_clips/real/*.mp4`, confirm a verdict + certainty + explanation render and the PDF downloads. Upload an audio file, confirm the honest "No audio model is installed." message. Open `/admin`, confirm the video model lists. Record each outcome.

- [ ] **Step 6: Write `README.md`** documenting the two-process run (Steps 2–4), the env vars, where logos go (`frontend/public/pesu.png`, `pesu-isfcr.png`), and a pointer to `docs/MODEL_PACKAGING_GUIDE.md` for adding models.

- [ ] **Step 7: Commit**

```bash
cd "C:/Users/taham/Documents/College/captstone/mainUI1"
git add README.md
git commit -m "docs: run instructions and end-to-end wiring" -m "" -m "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Self-Review (completed)

**Spec coverage:** main page (C1–C3), decision/score/explanation (C2), PDF (C3), header logos (C1), footer (C1), admin panel + add models (C4/A5), dynamic plugin contract (A2/A3/B1), routing by type with no user choice (A1/A4), video ships working (B2), image conditional (B3), audio framework-ready honest message (A4 `no_model`, verified D1 Step 5), subprocess isolation (A3), demo-grade admin gate (A5), no-fabrication errors (A3/A4). All spec sections map to a task.

**Placeholder scan:** no TBD/TODO; every code step carries real code. B3 is explicitly conditional with a precondition gate, not a placeholder. Logos and the audio model are external inputs, called out, with honest fallbacks.

**Type consistency:** `detect_media_type` → `"image"|"video"|"audio"|None`; `Registry.default_for` returns `path`/`weights`/`name` consumed by `analyze_file` and `run_plugin`; `run_plugin` return shape validated against `{decision∈{FAKE,REAL,UNCERTAIN}, score∈[0,1], explanation:str, details:dict}`; frontend `AnalyzeSuccess`/`ModelInfo` match the backend JSON. Consistent across tasks.

**Known limitation to surface during execution:** per project memory, the FSV-Net checkpoints have historically skewed toward calling inputs FAKE. The plan reports the model faithfully; improving model accuracy is out of scope here and should be raised separately if the demo needs balanced verdicts.
