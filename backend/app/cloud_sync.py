"""Keep model packages, app settings and the video model's support files in a private
Supabase Storage bucket, so a fresh server (a Hugging Face Space's disk is wiped on every
restart) can rebuild what it needs on startup. A no-op when Supabase is not configured."""
from __future__ import annotations

import io
import logging
import shutil
import zipfile
from pathlib import Path

from .config import BACKEND_ROOT, settings

BUCKET = "app-files"
log = logging.getLogger("analysis")


def _bucket():
    if not (settings.supabase_url and settings.supabase_key):
        return None
    from supabase import ClientOptions, create_client
    client = create_client(settings.supabase_url, settings.supabase_key,
                           options=ClientOptions(storage_client_timeout=300))
    try:
        client.storage.create_bucket(BUCKET, options={"public": False})
    except Exception:
        pass                                    # already exists
    return client.storage.from_(BUCKET)


def _zip_dir(folder: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(folder.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                z.write(p, p.relative_to(folder))
    return buf.getvalue()


def _upload(bucket, remote: str, data: bytes, content_type: str) -> None:
    bucket.upload(remote, data, {"upsert": "true", "content-type": content_type})


def _extract(data: bytes, dest: Path) -> None:
    tmp = dest.with_name(dest.name + ".partial")
    shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        z.extractall(tmp)
    shutil.rmtree(dest, ignore_errors=True)
    tmp.rename(dest)


# --- model packages --------------------------------------------------------------
def push_plugin(model_id: str, plugin_dir: Path) -> None:
    """Called after an admin install/replace. Failure is logged, not raised: the model
    still works on this server, it just would not survive a restart."""
    try:
        b = _bucket()
        if b is not None:
            _upload(b, f"plugins/{model_id}.zip", _zip_dir(plugin_dir), "application/zip")
            log.info("[storage] saved model %s", model_id)
    except Exception as e:
        log.warning("[storage] could not save model %s: %s", model_id, e)


def delete_plugin(model_id: str) -> None:
    try:
        b = _bucket()
        if b is not None:
            b.remove([f"plugins/{model_id}.zip"])
    except Exception as e:
        log.warning("[storage] could not delete model %s: %s", model_id, e)


def restore_plugins(model_ids: list[str], plugins_dir: Path) -> None:
    b = _bucket()
    if b is None:
        return
    plugins_dir.mkdir(parents=True, exist_ok=True)
    for mid in model_ids:
        dest = plugins_dir / mid
        if dest.exists():
            continue
        try:
            _extract(b.download(f"plugins/{mid}.zip"), dest)
            log.info("[storage] restored model %s", mid)
        except Exception as e:
            log.warning("[storage] model %s not restorable: %s", mid, e)


# --- single files (settings) -------------------------------------------------------
def push_file(local: Path, remote: str) -> None:
    try:
        b = _bucket()
        if b is not None:
            _upload(b, remote, local.read_bytes(), "application/json")
    except Exception as e:
        log.warning("[storage] could not save %s: %s", remote, e)


def pull_file(remote: str, local: Path) -> None:
    try:
        b = _bucket()
        if b is not None and not local.exists():
            local.parent.mkdir(parents=True, exist_ok=True)
            local.write_bytes(b.download(remote))
    except Exception:
        pass                                    # never saved yet: defaults apply


# --- the video model's support files (Surya's code + reference data) --------------
ASSETS = {"fsvnet_src": "assets/fsvnet_src.zip", "results": "assets/results.zip"}


def restore_assets() -> None:
    """Fetch FSVNET_SRC / FSVNET_RESULTS folders when this server does not have them."""
    b = None
    for local, remote in ((settings.fsvnet_src_dir, ASSETS["fsvnet_src"]),
                          (settings.results_dir, ASSETS["results"])):
        if local is None or local.exists():
            continue
        b = b or _bucket()
        if b is None:
            return
        try:
            _extract(b.download(remote), local)
            log.info("[storage] restored %s", local.relative_to(BACKEND_ROOT))
        except Exception as e:
            log.warning("[storage] %s not restorable: %s", remote, e)
