import logging
import re
import tempfile
import threading
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator
from starlette.concurrency import run_in_threadpool

from .ai_explain import AIUnavailable, explain
from . import cloud_sync
from .analyze import analyze_all, analyze_file
from .app_settings import MAX_WATERMARK, load_settings, save_settings
from .research import figure_path, load_research
from .config import settings
from .registry import Registry, RegistryError
from .store import get_store

app = FastAPI(title="Media Authenticity Verification")
app.add_middleware(
    CORSMiddleware, allow_origins=settings.allowed_origins,
    allow_origin_regex=settings.allowed_origin_regex,
    allow_methods=["*"], allow_headers=["*"])

ERROR_STATUS = {"unsupported_type": 415, "no_model": 422, "model_failed": 500}


def registry() -> Registry:
    return Registry(get_store(), settings.plugins_root / "plugins")


def require_admin(x_admin_password: str | None):
    if x_admin_password != settings.admin_password:
        raise HTTPException(status_code=401, detail="admin password required")


# --- analysis progress + log ------------------------------------------------
# Each analysis gets a job id (sent by the browser, or generated). Plugin progress
# lines are timestamped into JOBS for GET /api/progress/{id} and written to
# backend/logs/analysis.log and the console.
LOG_DIR = Path(__file__).resolve().parents[1] / "logs"
log = logging.getLogger("analysis")
if not log.handlers:
    LOG_DIR.mkdir(exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(message)s", "%Y-%m-%d %H:%M:%S")
    for h in (logging.FileHandler(LOG_DIR / "analysis.log", encoding="utf-8"), logging.StreamHandler()):
        h.setFormatter(fmt)
        log.addHandler(h)
    log.setLevel(logging.INFO)
    log.propagate = False

JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()
JOB_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")
MAX_JOBS = 50


def _job_start(job_id: str, filename: str) -> None:
    with JOBS_LOCK:
        while len(JOBS) >= MAX_JOBS:
            JOBS.pop(next(iter(JOBS)))          # drop the oldest
        JOBS[job_id] = {"t0": time.time(), "fraction": None, "lines": [], "done": False}
    log.info("[%s] start: %s", job_id[:8], filename)


def _job_progress(job_id: str, fraction, message: str) -> None:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            return
        elapsed = time.time() - job["t0"]
        job["lines"].append({"t": round(elapsed, 1), "msg": message})
        if fraction is not None:
            job["fraction"] = fraction
    log.info("[%s] %7.1fs  %s", job_id[:8], elapsed, message)


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...), job_id: str | None = Form(default=None)):
    return await _analyze(analyze_file, file, job_id)


@app.post("/api/analyze-all")
async def analyze_every_model(file: UploadFile = File(...), job_id: str | None = Form(default=None)):
    """Every enabled model for the file's media type, then a majority-vote fusion."""
    return await _analyze(analyze_all, file, job_id)


async def _analyze(fn, file: UploadFile, job_id: str | None):
    if not job_id or not JOB_ID.match(job_id):
        job_id = uuid.uuid4().hex
    suffix = Path(file.filename or "").suffix
    _job_start(job_id, file.filename or "")
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = Path(tmp.name)
    _job_progress(job_id, None, f"Upload received ({tmp_path.stat().st_size / 1e6:.1f} MB)")
    try:
        # off the event loop, so /api/progress keeps answering while a video runs
        result = await run_in_threadpool(
            fn, tmp_path, file.filename or "", registry(),
            plugin_env=settings.plugin_env(),
            on_progress=lambda f, m: _job_progress(job_id, f, m))
    except Exception as e:                      # never leak a traceback to the UI
        result = {"error": "model_failed",
                  "message": f"analysis failed: {type(e).__name__}: {e}"}
    finally:
        tmp_path.unlink(missing_ok=True)
    outcome = (result.get("decision") or result.get("fusion", {}).get("decision")
               or f"error {result.get('error')}: {str(result.get('message', ''))[:500]}")
    _job_progress(job_id, 1.0, f"Finished: {outcome}")
    with JOBS_LOCK:
        if job_id in JOBS:
            JOBS[job_id]["done"] = True
    status = ERROR_STATUS.get(result.get("error"), 200)
    return JSONResponse(result, status_code=status)


@app.get("/api/progress/{job_id}")
def progress(job_id: str):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="no such job")
        return {"fraction": job["fraction"], "done": job["done"],
                "elapsed": round(time.time() - job["t0"], 1), "lines": job["lines"][-60:]}


@app.on_event("startup")
def restore_from_storage():
    """Fresh server (e.g. a Hugging Face Space): fetch what the local disk lacks."""
    cloud_sync.restore_assets()
    try:
        ids = [m["id"] for m in registry().installed()]
    except Exception as e:
        log.warning("[storage] could not list models: %s", e)
        ids = []
    cloud_sync.restore_plugins(ids, settings.plugins_root / "plugins")
    cloud_sync.pull_file("settings/settings.json", _settings_path())


@app.get("/api/models")
def list_models():
    return registry().installed()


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


@app.delete("/api/models/{model_id}")
def delete_model(model_id: str, x_admin_password: str | None = Header(default=None)):
    require_admin(x_admin_password)
    try:
        registry().remove(model_id)
    except RegistryError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"ok": True}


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
    saved = save_settings(_settings_path(), body.watermark_text)
    cloud_sync.push_file(_settings_path(), "settings/settings.json")
    return saved


class ExplainBody(BaseModel):
    result: dict


@app.post("/api/explain")
def ai_explain(body: ExplainBody):
    """Plain-language summary of an analysis result. Optional: the UI copes with errors."""
    try:
        return explain(body.result)
    except AIUnavailable as e:
        return JSONResponse({"error": "ai_unavailable", "message": str(e)}, status_code=503)
    except Exception as e:                      # provider down, quota, bad key: no details leaked
        status = getattr(getattr(e, "response", None), "status_code", None)
        return JSONResponse({"error": "ai_failed",
                             "message": f"The AI provider did not answer ({status or type(e).__name__})."},
                            status_code=502)
