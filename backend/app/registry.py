from __future__ import annotations
import json, re, shutil, uuid, zipfile
from . import cloud_sync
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
            m = json.loads(mf.read_text(encoding="utf-8"))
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
        cloud_sync.push_plugin(pid, self.plugins_dir / pid)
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
        cloud_sync.push_plugin(model_id, self.plugins_dir / model_id)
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
        cloud_sync.delete_plugin(model_id)

    def installed(self) -> list[dict]:
        return [{"id": r.id, "name": r.name, "media_type": r.media_type,
                 "accepts": r.accepts, "enabled": r.enabled, "is_default": r.is_default}
                for r in self.store.list_rows()]

    def enabled_for(self, media_type: str) -> list[dict]:
        """Every enabled model for this media type, the default first."""
        out = []
        for r in self.store.list_rows():
            if r.media_type == media_type and r.enabled:
                pdir = Path(r.plugin_dir)
                if not pdir.exists():
                    pdir = self.plugins_dir / r.id
                out.append({"id": r.id, "name": r.name, "media_type": r.media_type,
                            "path": pdir, "weights": pdir / r.weights_file,
                            "entrypoint": r.entrypoint, "is_default": r.is_default})
        return sorted(out, key=lambda p: not p["is_default"])

    def default_for(self, media_type: str) -> dict | None:
        return next((p for p in self.enabled_for(media_type) if p["is_default"]), None)
